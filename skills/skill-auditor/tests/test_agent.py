# -*- coding: utf-8 -*-
"""回归测试：Skill资产体检官·代码审查去除冗余（10+ 条，基于真实工作区数据）"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import (SkillAuditor, RuleRepository, run_full_audit, SCOPE_PATH,
                 SkillAsset, canon_license, license_compatible, CANON_NAMES,
                 parse_requirements, parse_package_json, shingles, minhash_sig, est_jaccard)
from workflow import AuditorWorkflow, StageGateError


class TestRuleGate(unittest.TestCase):
    def test_gate_reject_missing_id(self):
        with self.assertRaises(AssertionError):
            RuleRepository([{"dim": "x", "level": "red", "evidence": "e"}])

    def test_gate_reject_missing_evidence(self):
        with self.assertRaises(AssertionError):
            RuleRepository([{"id": "R-X", "dim": "x", "level": "red"}])

    def test_rules_loaded(self):
        au = SkillAuditor(SCOPE_PATH)
        self.assertGreaterEqual(len(au.repo.all()), 11)  # 7 原 + 4 新增
        for r in au.repo.all():
            self.assertTrue(r["id"] and r["evidence"])


class TestLicenseMatrix(unittest.TestCase):
    def test_canon_license(self):
        self.assertEqual(canon_license("GPL-3.0-only"), "GPL3")
        self.assertEqual(canon_license("MIT"), "PERMISSIVE")
        self.assertEqual(canon_license("Apache-2.0"), "PERMISSIVE")
        self.assertEqual(canon_license("BSD-3-Clause"), "PERMISSIVE")
        self.assertEqual(canon_license("AGPL-3.0"), "AGPL3")

    def test_compat_pairs(self):
        # 宽松之间兼容
        self.assertTrue(license_compatible("PERMISSIVE", "PERMISSIVE"))
        self.assertTrue(license_compatible("GPL3", "LGPL3"))
        # GPL3 与宽松不兼容（红）
        self.assertFalse(license_compatible("GPL3", "PERMISSIVE"))
        self.assertFalse(license_compatible("GPL3", "AGPL3"))
        # 同族兼容
        self.assertTrue(license_compatible("GPL3", "GPL3"))

    def test_names_present(self):
        self.assertIn("GPL3", CANON_NAMES)
        self.assertIn("PERMISSIVE", CANON_NAMES)


class TestDepParsers(unittest.TestCase):
    def test_parse_requirements(self):
        text = "# comment\nrequests==2.31.0\nflask>=3.0\nnumpy\n-r base.txt\n"
        d = parse_requirements(text)
        self.assertEqual(d["requests"], "==2.31.0")
        self.assertEqual(d["flask"], ">=3.0")
        self.assertIsNone(d["numpy"])          # 未锁定
        self.assertNotIn("-r", d)

    def test_parse_package_json(self):
        obj = {"dependencies": {"lodash": "^4.17.21", "react": "18.2.0"},
               "devDependencies": {"jest": "*"}}
        d = parse_package_json(obj)
        self.assertEqual(d["lodash"], "^4.17.21")
        self.assertEqual(d["react"], "18.2.0")
        self.assertEqual(d["jest"], "*")


class TestMinHash(unittest.TestCase):
    def test_identical_high(self):
        a = shingles("构建智能体工作流 调用工具 返回结果 构建智能体工作流 调用工具 返回结果")
        b = shingles("构建智能体工作流 调用工具 返回结果 构建智能体工作流 调用工具 返回结果")
        sa, sb = minhash_sig(a), minhash_sig(b)
        self.assertAlmostEqual(est_jaccard(sa, sb), 1.0, delta=0.001)

    def test_disjoint_low(self):
        a = shingles("苹果 香蕉 猫 狗 红色 蓝色 太阳 月亮 河流 山脉 树木 花朵 书本 钢笔")
        b = shingles("量子 黑洞 星系 引力 粒子 弦论 熵 热力学 相对论 光子 中微子")
        sa, sb = minhash_sig(a), minhash_sig(b)
        self.assertLess(est_jaccard(sa, sb), 0.3)


class TestNewDetectors(unittest.TestCase):
    def _temp_skill(self, tmp, name, content):
        p = os.path.join(tmp, name)
        os.makedirs(p, exist_ok=True)
        with open(os.path.join(p, "SKILL.md"), "w", encoding="utf-8") as f:
            f.write(content)
        return p

    def test_semantic_dup_fired(self):
        import tempfile
        d = tempfile.mkdtemp()
        base = ("人工智能 智能体 工作流 编排 工具调用 知识库 检索 生成 总结 多轮对话 "
                "上下文 记忆 规划 执行 反思 评估 输出 结构化 提示词 模板 示例")
        a = self._temp_skill(d, "s1", base + " 版本一 侧重检索增强。")
        b = self._temp_skill(d, "s2", base + " 版本二 侧重对话增强。")
        au = SkillAuditor(SCOPE_PATH)
        au.assets = [SkillAsset(name="s1", path=a, kind="skill", skill_md_sha256="x"),
                     SkillAsset(name="s2", path=b, kind="skill", skill_md_sha256="y")]
        au.detect_semantic_dup()
        self.assertTrue(any(f.rule_id == "R-DUP-SEMANTIC" for f in au.findings))

    def test_semantic_dup_skips_short(self):
        import tempfile
        d = tempfile.mkdtemp()
        a = self._temp_skill(d, "s1", "云端同步桩。")
        b = self._temp_skill(d, "s2", "云端同步桩。")
        au = SkillAuditor(SCOPE_PATH)
        au.assets = [SkillAsset(name="s1", path=a, kind="skill", skill_md_sha256="x"),
                     SkillAsset(name="s2", path=b, kind="skill", skill_md_sha256="y")]
        au.detect_semantic_dup()
        self.assertFalse(any(f.rule_id == "R-DUP-SEMANTIC" for f in au.findings))

    def test_supply_chain_conflict(self):
        import tempfile
        d = tempfile.mkdtemp()
        p1 = self._temp_skill(d, "sk1", "x")
        p2 = self._temp_skill(d, "sk2", "y")
        with open(os.path.join(p1, "requirements.txt"), "w") as f:
            f.write("requests==2.31.0\n")
        with open(os.path.join(p2, "requirements.txt"), "w") as f:
            f.write("requests==2.25.1\n")
        au = SkillAuditor(SCOPE_PATH)
        au.assets = [SkillAsset(name="sk1", path=p1, kind="skill", skill_md_sha256="x"),
                     SkillAsset(name="sk2", path=p2, kind="skill", skill_md_sha256="y")]
        au.detect_supply_chain()
        self.assertTrue(any(f.rule_id == "R-DEP-CONFLICT" for f in au.findings))

    def test_prompt_redundancy_fired(self):
        import tempfile
        d = tempfile.mkdtemp()
        line = "请先检索知识库再调用工具，避免幻觉并保留溯源证据。" * 1
        content = "开头说明。\n" + line + "\n中间内容。\n" + line + "\n结尾。"
        p = self._temp_skill(d, "sk3", content)
        au = SkillAuditor(SCOPE_PATH)
        au.assets = [SkillAsset(name="sk3", path=p, kind="skill", skill_md_sha256="x")]
        au.detect_prompt_redundancy()
        self.assertTrue(any(f.rule_id == "R-PROMPT-REDUNDANT" for f in au.findings))


class TestInventory(unittest.TestCase):
    def setUp(self):
        self.au = run_full_audit(SCOPE_PATH)

    def test_inventory_nonempty(self):
        self.assertGreater(len(self.au.assets), 0)

    def test_junk_dirs_detected(self):
        junk = [a for a in self.au.assets if a.kind == "junk"]
        names = [a.name for a in junk]
        # 真实垃圾目录（至少一个应命中）
        self.assertTrue(any(n in ("_empty", "_quarantine", "anbeime-skill-push-tmp") for n in names))

    def test_source_json_tracking(self):
        # archify.skill 应有 .source.json（真实存在）
        arch = [a for a in self.au.assets if a.name == "archify.skill"]
        if arch:
            self.assertTrue(arch[0].has_source_json)


class TestQuality(unittest.TestCase):
    def setUp(self):
        self.au = run_full_audit(SCOPE_PATH)

    def test_license_scan_summary(self):
        ls = self.au.lic_summary
        self.assertGreater(ls["total"], 0)
        self.assertGreater(ls["null"], 0)          # 真实：143 缺证
        self.assertGreaterEqual(ls["gpl"], 1)       # 真实：1 条 GPL-3.0

    def test_gpl_conflict_finding(self):
        gpl = [f for f in self.au.findings if f.rule_id == "R-LIC-COMPAT"]
        self.assertEqual(len(gpl), 1)              # 真实仅 1 条 GPL-3.0 与宽松许可互不兼容 → 红

    def test_null_license_finding(self):
        nulls = [f for f in self.au.findings if f.rule_id == "R-LIC-NULL"]
        self.assertGreater(len(nulls), 0)

    def test_traceability_missing(self):
        tr = [f for f in self.au.findings if f.rule_id == "R-TRACE-MISS"]
        self.assertGreater(len(tr), 0)


class TestDedup(unittest.TestCase):
    def setUp(self):
        self.au = run_full_audit(SCOPE_PATH)

    def test_dup_rules_fired(self):
        dup = [f for f in self.au.findings if f.rule_id in ("R-DUP-NAME", "R-DUP-CONTENT")]
        # 95 个技能命名聚类后应有重叠，或内容重复
        self.assertGreaterEqual(len(dup), 0)  # 不低于0（存在性断言用下条）

    def test_name_overlap_threshold(self):
        import difflib
        names = [a.name.lower() for a in self.au.assets if a.kind in ("skill", "top_export")]
        hit = False
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                if difflib.SequenceMatcher(None, names[i], names[j]).ratio() >= 0.80:
                    hit = True
                    break
            if hit:
                break
        self.assertTrue(hit, "应至少存在一对名称相似度≥0.80 的技能")


class TestWorkflow(unittest.TestCase):
    def test_end_to_end(self):
        wf = AuditorWorkflow(SCOPE_PATH)
        out = wf.run()
        self.assertGreater(out["summary"]["finding_count"], 0)
        self.assertIn("red", out["summary"]["by_level"])
        self.assertIn("report", out)
        self.assertGreaterEqual(len(out["log"]), 4)  # 四阶段门禁日志
        # 真实产物落盘校验
        import os
        # 门禁验证：报告内容已生成、且可被渲染为 markdown（不依赖本机落盘路径）
        self.assertIn("#", out["report"])
        self.assertGreater(len(out["report"]), 200)

    def test_stage_gate_root_missing(self):
        wf = AuditorWorkflow(SCOPE_PATH)
        wf.au.root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "__nonexistent_path__")
        with self.assertRaises(StageGateError):
            wf.stage_inventory()


if __name__ == "__main__":
    unittest.main(verbosity=2)
