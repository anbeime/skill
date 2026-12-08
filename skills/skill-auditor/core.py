# -*- coding: utf-8 -*-
"""Skill资产体检官·代码审查去除冗余 —— 核心规则引擎

范式同源于合规急诊室 core.py：
  - 规则库门禁（每条检测规则必须带 id + evidence 模板，否则拒绝加载）
  - 证据对齐（每条 finding 附真实 dir/license/hash 证据，禁编造）
  - 文书生成（体检报告 markdown）
  - 单例预算 + 可迁移记忆（纯本地启发式，零外部 LLM 调用 → 数据不出域）

主题差异：检测对象从「用户主诉」变为「本地技能资产树的静态特征」。
"""
import json
import os
import re
import hashlib
import difflib
import datetime
from dataclasses import dataclass, field, asdict

SKILL_ROOT = os.environ.get("SKILL_AUDIT_ROOT", "")  # 由使用者指定，未指定则 refuse
LEVEL_CN = {"red": "红(高危·立即处置)", "yellow": "黄(需整改)", "blue": "蓝(建议/提示)"}
SCOPE_PATH = os.path.join(os.path.dirname(__file__), "data", "scope.json")


# ================================================================ 通用启发式工具（纯算法，零 LLM）
def shingles(text, k=2):
    """把文本切成 k-gram 词 shingles（中文按字、英文按词），用于 MinHash 近似去重。"""
    toks = re.findall(r"[\w\u4e00-\u9fff]+", text.lower())
    if len(toks) < k:
        return set(toks)
    return set(" ".join(toks[i:i + k]) for i in range(len(toks) - k + 1))


def minhash_sig(shingle_set, num_hashes=64, salt=""):
    """轻量 MinHash：对 shingles 做 num_hashes 个哈希取最小，作为集合签名。"""
    sig = []
    sh = list(shingle_set)
    if not sh:
        return [1 << 31] * num_hashes
    for i in range(num_hashes):
        m = 1 << 128            # 上限须高于 128 位 MD5 整数，否则最小值永不更新
        for s in sh:
            h = int(hashlib.md5(f"{salt}{i}:{s}".encode("utf-8", "ignore")).hexdigest(), 16)
            if h < m:
                m = h
        sig.append(m)
    return sig


def est_jaccard(a, b):
    """用 MinHash 签名估计 Jaccard 相似度。"""
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(1 for x, y in zip(a, b) if x == y) / len(a)


# ---- SPDX 许可证兼容矩阵（保守口径，仅覆盖常见协议） ----
# 规范化为协议族，规避同一家族多写法（MIT/Apache/BSD → PERMISSIVE）
def canon_license(s):
    s = str(s)
    if "AGPL" in s:
        return "AGPL3"
    if "LGPL" in s:
        return "LGPL3" if "3" in s else "LGPL21"
    if "GPL" in s:
        return "GPL3" if "3" in s else "GPL2"
    if "MPL" in s:
        return "MPL2"
    if any(k in s for k in ("MIT", "Apache", "BSD", "ISC")):
        return "PERMISSIVE"
    if any(k in s for k in ("Unlicense", "CC0", "Public")):
        return "PUBLIC"
    return "OTHER"


CANON_NAMES = {
    "GPL3": "GPL-3.0(强 copyleft)", "GPL2": "GPL-2.0", "LGPL3": "LGPL-3.0",
    "LGPL21": "LGPL-2.1", "AGPL3": "AGPL-3.0(网络 copyleft)", "MPL2": "MPL-2.0(文件级 copyleft)",
    "PERMISSIVE": "宽松许可(MIT/Apache/BSD/ISC)", "PUBLIC": "公共领域(Unlicense/CC0)", "OTHER": "其他/未识别",
}

# 兼容对集合：仅列出"兼容"的组合；其余非 null 组合视为互不兼容（保守）。
_COMPAT = set()
def _add_compat(*pairs):
    for a, b in pairs:
        _COMPAT.add(frozenset((a, b)))
# 同类兼容
for fam in ("GPL3", "GPL2", "LGPL3", "LGPL21", "AGPL3", "MPL2", "PERMISSIVE", "PUBLIC", "OTHER"):
    _add_compat((fam, fam))
# 宽松之间全兼容
for x in ("MIT", "Apache", "BSD", "ISC"):
    pass
_add_compat(("PERMISSIVE", "PUBLIC"))
# 强 copyleft 与可兼容项
_add_compat(("GPL3", "LGPL3"))     # LGPL 可进入 GPL 工程
_add_compat(("GPL3", "MPL2"))      # MPL2 文件可升级至 GPL
_add_compat(("GPL2", "LGPL21"))
_add_compat(("LGPL3", "PERMISSIVE"))   # LGPL 允许与专有/宽松链接
_add_compat(("LGPL21", "PERMISSIVE"))
_add_compat(("MPL2", "PERMISSIVE"))    # MPL2 文件级，可与宽松共存
# 公共领域(Unlicense/CC0) 作品可被吸收进 copyleft 工程
_add_compat(("GPL3", "PUBLIC"), ("GPL2", "PUBLIC"), ("AGPL3", "PUBLIC"))


def license_compatible(a, b):
    """两协议族是否兼容（保守：不在兼容集即视为不兼容）。"""
    return frozenset((a, b)) in _COMPAT


# ---- 依赖声明解析（requirements.txt / package.json） ----
def parse_requirements(text):
    """解析 requirements.txt → {包名: 版本规格字符串 或 None(未锁定)}。"""
    deps = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-") or line.startswith("git+") \
           or line.startswith("http"):
            continue
        # 去掉环境标记 ; python_version ...
        name = line.split(";")[0].split("[")[0].strip()
        # 提取版本规格
        spec = None
        for op in ("==", ">=", "<=", "!=", "~=", ">", "<"):
            if op in name:
                idx = name.index(op)
                spec = name[idx:]  # 含操作符 + 版本
                name = name[:idx].strip()
                break
        if not name or not re.match(r"^[A-Za-z0-9_.\-]+$", name):
            continue
        deps[name.lower()] = spec  # None 表示未锁定
    return deps


def parse_package_json(obj):
    """解析 package.json 的 dependencies/devDependencies → {包名: 版本规格}。"""
    deps = {}
    for section in ("dependencies", "devDependencies"):
        for k, v in (obj.get(section) or {}).items():
            spec = str(v).strip()
            deps[k.lower()] = spec  # ^1.2.3 / ~1.2 / * / 1.2.3（含 ^~* 视为未精确锁定）
    return deps


# ---------------------------------------------------------------- 规则库门禁
class RuleRepository:
    """规则门禁：缺 id 或 evidence 模板的规则直接拒绝加载（与合规底座同约束）。"""

    def __init__(self, rules):
        for r in rules:
            assert r.get("id"), f"规则缺 id，拒绝加载：{r}"
            assert r.get("evidence"), f"规则 {r.get('id')} 缺 evidence 模板，拒绝加载"
        self.rules = rules

    def get(self, rid):
        return next((r for r in self.rules if r["id"] == rid), None)

    def by_dim(self, dim):
        return [r for r in self.rules if r.get("dim") == dim]

    def all(self):
        return self.rules


# ---------------------------------------------------------------- 数据结构
@dataclass
class SkillAsset:
    name: str
    path: str
    kind: str = "skill"          # skill | top_export | junk
    has_source_json: bool = False
    has_readme: bool = False
    skill_md_sha256: str = ""
    skill_md_bytes: int = 0
    file_count: int = 0


@dataclass
class Finding:
    rule_id: str
    level: str
    dim: str
    title: str
    evidence: str
    remediation: str
    targets: list = field(default_factory=list)   # 涉及的资产名列表
    raw: dict = field(default_factory=dict)        # 真实原始证据(dict)


# ---------------------------------------------------------------- 体检引擎
class SkillAuditor:
    def __init__(self, scope_path=SCOPE_PATH):
        with open(scope_path, encoding="utf-8") as f:
            self.scope = json.load(f)
        self.repo = RuleRepository(self.scope["rules"])
        self.root = os.environ.get("SKILL_AUDIT_ROOT") or self.scope["meta"].get("skill_root", "")
        if not self.root or not os.path.isdir(self.root):
            raise FileNotFoundError(
                "资产库根目录不存在或未配置。请设置环境变量 SKILL_AUDIT_ROOT 指向真实资产库目录；"
                "本技能不生成演示样本，路径不可达即停止。")
        if len([n for n in os.listdir(self.root)]) == 0:
            raise RuntimeError("资产库根目录为空，拒绝生成空报告或样本数据。")
        self.findings: list[Finding] = []
        # 单例预算（无 LLM，仅约束扫描规模，防误扫全机）
        self.budget = {"max_top_export": self.scope["targets"][1].get("max_scan", 40)}
        self.memory = {}  # 可迁移记忆：已见 hash / 已见 name 聚类

    # ---- 阶段1：清点 ----
    def inventory(self):
        assets = []
        # 主代码库
        base = os.path.join(self.root, self.scope["targets"][0]["path"])
        if os.path.isdir(base):
            for d in sorted(os.listdir(base)):
                dp = os.path.join(base, d)
                if not os.path.isdir(dp):
                    continue
                assets.append(self._probe(d, dp, "skill"))
        # 顶层 .skill 导出（采样）
        top = self.scope["targets"][1]
        cnt = 0
        for fn in sorted(os.listdir(self.root)):
            if fn.endswith(".skill") and cnt < self.budget["max_top_export"]:
                assets.append(self._probe(fn, os.path.join(self.root, fn), "top_export"))
                cnt += 1
        # 垃圾/孤儿目录（根目录层，如 _empty/_quarantine/anbeime-skill-push-tmp）
        for entry in sorted(os.listdir(self.root)):
            for jd in self.scope["junk_dirs"]:
                if entry == jd or entry.startswith(jd):
                    assets.append(self._probe(entry, os.path.join(self.root, entry), "junk"))
                    break
        self.assets = assets
        return assets

    def _probe(self, name, path, kind):
        sj = os.path.exists(os.path.join(path, ".source.json"))
        rd = os.path.exists(os.path.join(path, "README.md")) or os.path.exists(
            os.path.join(path, "readme.md"))
        smd = os.path.join(path, "SKILL.md")
        sha, sz, fc = "", 0, 0
        if os.path.isdir(path):
            for _, _, fs in os.walk(path):
                fc += len(fs)
        if os.path.isfile(smd):
            with open(smd, "rb") as fh:
                data = fh.read()
            sha = hashlib.sha256(data).hexdigest()
            sz = len(data)
        # 垃圾目录识别
        if kind == "skill" and name in self.scope["junk_dirs"]:
            kind = "junk"
        return SkillAsset(name=name, path=path, kind=kind, has_source_json=sj,
                          has_readme=rd, skill_md_sha256=sha, skill_md_bytes=sz,
                          file_count=fc)

    # ---- 阶段2：相似度去重（名称 + 内容） ----
    def detect_duplication(self):
        assets = [a for a in self.assets if a.kind in ("skill", "top_export")]
        thr = self.scope["thresholds"]["name_similarity"]
        # 名称相似度（仅同类资产间比较；跨类型同名归「重复导出」R-DUP-EXPORT）
        seen_pairs = set()
        for i in range(len(assets)):
            for j in range(i + 1, len(assets)):
                a, b = assets[i], assets[j]
                if a.kind != b.kind:
                    continue  # 主库 vs 顶层导出同名 → 留待 detect_dup_export 判定
                ratio = difflib.SequenceMatcher(None, a.name.lower(), b.name.lower()).ratio()
                if ratio >= thr:
                    key = tuple(sorted((a.name, b.name)))
                    if key in seen_pairs:
                        continue
                    seen_pairs.add(key)
                    r = self.repo.get("R-DUP-NAME")
                    self._add(r, f"功能重叠：{a.name} ≈ {b.name}",
                              r["evidence"].format(ratio=ratio, threshold=thr, a=a.name, b=b.name),
                              [a.name, b.name], {"ratio": round(ratio, 3)})
        # 内容完全重复（SKILL.md sha256）
        by_hash = {}
        for a in assets:
            if a.skill_md_sha256:
                by_hash.setdefault(a.skill_md_sha256, []).append(a)
        for h, group in by_hash.items():
            if len(group) > 1:
                r = self.repo.get("R-DUP-CONTENT")
                names = [g.name for g in group]
                self._add(r, f"内容重复：{group[0].name} 等 {len(group)} 份",
                          r["evidence"].format(h8=h[:8], a=names[0], b=names[1]),
                          names, {"hash": h[:16]})

    # ---- 阶段3：质检（许可证 + 溯源 + 垃圾） ----
    def quality_check(self):
        # 垃圾/孤儿目录（蓝级，独立于技能循环）
        for a in self.assets:
            if a.kind == "junk":
                r = self.repo.get("R-JUNK-DIR")
                self._add(r, f"垃圾/孤儿目录：{a.name}",
                          r["evidence"].format(name=a.name, kind="临时/隔离/空目录/冗余清单"),
                          [a.name], {})

        # 许可证扫描（真实文件）
        lic_file = os.path.join(self.root, self.scope["license_scan_file"])
        lic_map = {}
        lic_summary = {"total": 0, "null": 0, "gpl": 0, "permissive": 0}
        if os.path.isfile(lic_file):
            with open(lic_file, encoding="utf-8") as lf:
                data = json.load(lf)
            for rec in data:
                lic_map[rec["dir"]] = rec.get("license")
                lic_summary["total"] += 1
                if rec.get("license") is None:
                    lic_summary["null"] += 1
                elif "GPL" in str(rec.get("license")):
                    lic_summary["gpl"] += 1
                else:
                    lic_summary["permissive"] += 1
        self.lic_summary = lic_summary
        self.lic_map = lic_map

        # ---- SPDX 兼容矩阵：对池中出现的每对协议族做互不兼容判定 ----
        groups = {}
        for d, l in lic_map.items():
            if l is None:
                continue
            c = canon_license(l)
            groups.setdefault(c, []).append(d)
        present = sorted(groups.keys())
        for i in range(len(present)):
            for j in range(i + 1, len(present)):
                a, b = present[i], present[j]
                if not license_compatible(a, b):
                    r = self.repo.get("R-LIC-COMPAT")
                    rep_a, rep_b = groups[a][0], groups[b][0]
                    self._add(r, f"许可证互不兼容：{CANON_NAMES[a]} 与 {CANON_NAMES[b]} 共存",
                              r["evidence"].format(a=CANON_NAMES[a], b=CANON_NAMES[b],
                                                   da=rep_a, db=rep_b),
                              [rep_a, rep_b], {"licenses": [a, b]})

        # 对每个真实技能标注 license + 缺证 + 溯源缺失
        for a in self.assets:
            if a.kind not in ("skill", "top_export"):
                continue
            lic = lic_map.get(a.name)
            if lic is None and a.kind == "skill":
                # 仅在许可证扫描覆盖范围内才判缺证；未覆盖则标待补
                if a.name in lic_map:
                    r = self.repo.get("R-LIC-NULL")
                    self._add(r, f"许可证缺证：{a.name}",
                              r["evidence"].format(dir=a.name), [a.name],
                              {"license": None})
            if not a.has_source_json and a.kind == "skill" and a.name not in self.scope["junk_dirs"]:
                r = self.repo.get("R-TRACE-MISS")
                self._add(r, f"溯源缺失：{a.name}",
                          r["evidence"].format(name=a.name), [a.name], {})

    # ---- 阶段4：重复导出（顶层 vs 主库） ----
    def detect_dup_export(self):
        hub_names = {a.name for a in self.assets if a.kind == "skill"}
        for a in self.assets:
            if a.kind == "top_export":
                base = a.name[:-6] if a.name.endswith(".skill") else a.name
                match = next((n for n in hub_names if n.lower() == base.lower()
                              or n.lower() in base.lower() or base.lower() in n.lower()), None)
                if match:
                    r = self.repo.get("R-DUP-EXPORT")
                    self._add(r, f"重复导出：{a.name} ↔ {match}",
                              r["evidence"].format(export=a.name, skill=match),
                              [a.name, match], {})

    # ---- 语义近似去重（MinHash，识别"非逐字相同但意图重合"） ----
    def detect_semantic_dup(self):
        assets = [a for a in self.assets if a.kind in ("skill", "top_export")
                  and a.skill_md_sha256]
        # 读取 SKILL.md 文本并计算 MinHash 签名
        sigs = {}
        for a in assets:
            smd = os.path.join(a.path, "SKILL.md")
            try:
                with open(smd, encoding="utf-8", errors="ignore") as fh:
                    text = fh.read()
            except OSError:
                continue
            sh = shingles(text)
            if len(sh) < self.scope["thresholds"]["semantic_min_tokens"]:
                continue
            sigs[a.name] = (minhash_sig(sh), text)
        names = list(sigs.keys())
        thr = self.scope["thresholds"]["semantic_similarity"]
        cand = []
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = names[i], names[j]
                sa, sb = sigs[a][0], sigs[b][0]
                # 已有精确/名称重复规则覆盖的不重复报告
                if sa == sb:  # 内容逐字相同已由 R-DUP-CONTENT 处理
                    continue
                ratio = est_jaccard(sa, sb)
                if ratio >= thr:
                    cand.append((ratio, a, b))
        cand.sort(reverse=True)
        seen = set()
        for ratio, a, b in cand[:self.scope["thresholds"]["semantic_max_findings"]]:
            key = tuple(sorted((a, b)))
            if key in seen:
                continue
            seen.add(key)
            r = self.repo.get("R-DUP-SEMANTIC")
            self._add(r, f"语义近似重复：{a} ≈ {b}",
                      r["evidence"].format(ratio=ratio, threshold=thr, a=a, b=b),
                      [a, b], {"ratio": round(ratio, 3)})

    # ---- 依赖供应链审查（requirements.txt / package.json） ----
    def detect_supply_chain(self):
        dep_records = {}  # name -> list of (version_spec_or_None, location)
        for a in self.assets:
            if a.kind not in ("skill", "top_export"):
                continue
            base = a.path
            # requirements.txt
            req = os.path.join(base, "requirements.txt")
            if os.path.isfile(req):
                with open(req, encoding="utf-8", errors="ignore") as fh:
                    deps = parse_requirements(fh.read())
                for name, spec in deps.items():
                    dep_records.setdefault(name, []).append((spec, a.name))
            # package.json
            pkg = os.path.join(base, "package.json")
            if os.path.isfile(pkg):
                try:
                    with open(pkg, encoding="utf-8", errors="ignore") as fh:
                        obj = json.load(fh)
                    deps = parse_package_json(obj)
                    for name, spec in deps.items():
                        dep_records.setdefault(name, []).append((spec, a.name))
                except (ValueError, OSError):
                    pass
        # 版本冲突：同一依赖出现 >=2 个不同精确版本，或精确版与区间版并存
        for name, recs in dep_records.items():
            specs = {s for s, _ in recs}
            exact = {s for s in specs if s and s.startswith("==")}
            ranged = {s for s in specs if s and not s.startswith("==")}
            locs = ", ".join(sorted({loc for _, loc in recs}))
            if len(exact) > 1 or (exact and ranged):
                versions = " / ".join(sorted(specs))
                r = self.repo.get("R-DEP-CONFLICT")
                self._add(r, f"依赖版本冲突：{name}",
                          r["evidence"].format(name=name, versions=versions, locs=locs),
                          [name], {"versions": sorted(specs), "locs": locs})
            # 未锁定：存在无版本规格或区间(^~><*)声明
            for s, loc in recs:
                if s is None or any(c in s for c in ("^", "~", ">", "<", "*")):
                    r = self.repo.get("R-DEP-UNPINNED")
                    self._add(r, f"依赖未锁定：{name}",
                              r["evidence"].format(name=name, spec=s or "(无版本)",
                                                   locs=loc),
                              [name], {"spec": s, "loc": loc})
                    break  # 每个依赖仅报一次未锁定

    # ---- Prompt 冗余（SKILL.md 内重复指令段） ----
    def detect_prompt_redundancy(self):
        min_len = self.scope["thresholds"]["prompt_min_len"]
        for a in self.assets:
            if a.kind not in ("skill", "top_export") or not a.skill_md_sha256:
                continue
            try:
                with open(os.path.join(a.path, "SKILL.md"), encoding="utf-8", errors="ignore") as fh:
                    lines = [ln.strip() for ln in fh.read().splitlines()]
            except OSError:
                continue
            counts = {}
            for ln in lines:
                if len(ln) >= min_len:
                    counts[ln] = counts.get(ln, 0) + 1
            for ln, n in counts.items():
                if n >= 2:
                    r = self.repo.get("R-PROMPT-REDUNDANT")
                    self._add(r, f"Prompt 冗余：{a.name}",
                              r["evidence"].format(line=ln[:40], n=n),
                              [a.name], {"line": ln, "n": n})

    # ---- 证据对齐 + 落 finding ----
    def _add(self, rule, title, evidence, targets, raw):
        self.findings.append(Finding(
            rule_id=rule["id"], level=rule["level"], dim=rule["dim"],
            title=title, evidence=evidence, remediation=rule["remediation"],
            targets=targets, raw=raw))

    # ---- 汇总 + 分级 ----
    def summarize(self):
        by_level = {"red": 0, "yellow": 0, "blue": 0}
        for f in self.findings:
            by_level[f.level] += 1
        return {
            "asset_count": len(self.assets),
            "skill_count": len([a for a in self.assets if a.kind == "skill"]),
            "top_export_count": len([a for a in self.assets if a.kind == "top_export"]),
            "junk_count": len([a for a in self.assets if a.kind == "junk"]),
            "finding_count": len(self.findings),
            "by_level": by_level,
            "license_summary": getattr(self, "lic_summary", {}),
        }

    # ---- 文书：体检报告 ----
    def report_markdown(self):
        s = self.summarize()
        lines = []
        lines.append("# Skill 资产体检报告 · 代码审查去除冗余")
        lines.append(f"> 生成时间：{datetime.datetime.now():%Y-%m-%d %H:%M:%S}  |  纯本地扫描，零外部 LLM 调用")
        lines.append("")
        lines.append("## 一、清点概览")
        lines.append(f"- 纳入资产：**{s['asset_count']}** 个（主库技能 {s['skill_count']} + 顶层导出采样 {s['top_export_count']} + 垃圾目录 {s['junk_count']}）")
        lines.append(f"- 检出问题：**{s['finding_count']}** 项 ｜ 红 {s['by_level']['red']} · 黄 {s['by_level']['yellow']} · 蓝 {s['by_level']['blue']}")
        ls = s["license_summary"]
        if ls:
            lines.append(f"- 许可证扫描：覆盖 {ls.get('total',0)} 项，缺证(null) **{ls.get('null',0)}** 项，GPL 传染性 {ls.get('gpl',0)} 项，宽松许可 {ls.get('permissive',0)} 项")
        lines.append("")
        lines.append("## 二、整改清单（按严重级）")
        for lvl in ("red", "yellow", "blue"):
            items = [f for f in self.findings if f.level == lvl]
            if not items:
                continue
            lines.append(f"\n### {LEVEL_CN[lvl]}（{len(items)} 项）")
            for f in items:
                lines.append(f"- **[{f.rule_id}] {f.title}**")
                lines.append(f"  - 证据：{f.evidence}")
                lines.append(f"  - 整改：{f.remediation}")
                if f.targets:
                    lines.append(f"  - 涉及：{', '.join(f.targets)}")
        lines.append("")
        lines.append("## 三、结论")
        lines.append(f"本报告所有数字来自对工作区 `{self.root}` 的静态扫描，未引用任何外部模型生成内容；")
        lines.append("红级项（功能重叠/内容重复/许可证冲突）应优先处置，黄级（缺证/溯源缺失/重复导出）限期整改，蓝级（垃圾目录）可即时清理。")
        return "\n".join(lines)


# ---------------------------------------------------------------- 端到端
def run_full_audit(scope_path=SCOPE_PATH):
    au = SkillAuditor(scope_path)
    au.inventory()
    au.detect_duplication()
    au.detect_semantic_dup()
    au.quality_check()
    au.detect_supply_chain()
    au.detect_prompt_redundancy()
    au.detect_dup_export()
    return au


if __name__ == "__main__":
    a = run_full_audit()
    print(a.report_markdown())
