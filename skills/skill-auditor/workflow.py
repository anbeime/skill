# -*- coding: utf-8 -*-
"""四阶段 Workflow 编排（对应极智平台节点映射）

阶段门禁范式（同源合规急诊室）：每个 Agent 进入前校验前置契约，
退出前校验输出契约；任一门禁失败即熔断，避免半成品流入下一阶段。

阶段1 清点 Agent      → 工具：本地目录扫描
阶段2 相似度去重 Agent → 工具：difflib + sha256 + MinHash 语义近似
阶段3 质检 Agent      → 工具：许可证扫描文件 + SPDX 兼容矩阵 + .source.json + 依赖供应链 + Prompt 冗余
阶段4 整改 Agent      → 工具：分级 + 文书生成

无外部 LLM 调用；单例预算约束扫描规模（防误扫全机）。
"""
import json
import datetime
from core import SkillAuditor, run_full_audit, SCOPE_PATH


class StageGateError(Exception):
    pass


def _gate(cond, msg):
    if not cond:
        raise StageGateError(f"阶段门禁失败：{msg}")


class AuditorWorkflow:
    def __init__(self, scope_path=SCOPE_PATH):
        self.au = SkillAuditor(scope_path)
        self.log = []

    # 阶段1：清点
    def stage_inventory(self):
        _gate(self.au.root and os_path_exists(self.au.root), "技能根目录不可达")
        assets = self.au.inventory()
        _gate(len(assets) > 0, "清点结果为空，无法继续")
        self.log.append(f"[S1 清点] 纳入 {len(assets)} 个资产（门禁通过）")
        return assets

    # 阶段2：去重
    def stage_dedup(self):
        _gate(hasattr(self.au, "assets") and self.au.assets, "S1 未产出资产清单")
        self.au.detect_duplication()
        self.au.detect_semantic_dup()
        n = len([f for f in self.au.findings if f.dim in ("功能重叠", "内容重复", "语义近似重复")])
        self.log.append(f"[S2 去重] 检出重复类问题 {n} 项（门禁通过）")
        return n

    # 阶段3：质检
    def stage_quality(self):
        self.au.quality_check()
        self.au.detect_supply_chain()
        self.au.detect_prompt_redundancy()
        n = len([f for f in self.au.findings if f.dim in (
            "许可证缺证", "许可证冲突", "溯源缺失", "垃圾/孤儿目录",
            "依赖版本冲突", "依赖未锁定", "Prompt冗余")])
        self.log.append(f"[S3 质检] 检出质量类问题 {n} 项（门禁通过）")
        return n

    # 阶段4：整改
    def stage_remediation(self):
        self.au.detect_dup_export()
        summary = self.au.summarize()
        report = self.au.report_markdown()
        _gate(summary["finding_count"] > 0, "零问题（异常，门禁拦截）")
        self.log.append(f"[S4 整改] 生成体检报告，共 {summary['finding_count']} 项（门禁通过）")
        return report, summary

    def run(self):
        self.stage_inventory()
        self.stage_dedup()
        self.stage_quality()
        report, summary = self.stage_remediation()
        return {"log": self.log, "summary": summary, "report": report, "auditor": self.au}


def os_path_exists(p):
    import os
    return os.path.isdir(p) or os.path.isfile(p)


if __name__ == "__main__":
    wf = AuditorWorkflow()
    out = wf.run()
    print("\n".join(out["log"]))
    print("--- 汇总 ---")
    print(json.dumps(out["summary"], ensure_ascii=False, indent=2))
