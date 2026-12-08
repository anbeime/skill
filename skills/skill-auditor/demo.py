# -*- coding: utf-8 -*-
"""端到端 demo：对 SKILL_AUDIT_ROOT 指定的真实资产库跑四阶段体检，输出可核验产物。

输出：
  outputs/audit_report.md      体检报告（markdown）
  outputs/run_summary.json     结构化汇总（资产数/问题数/分级/许可证统计）
"""
import json
import os
import datetime
import sys
from workflow import AuditorWorkflow

OUT_DIR = os.path.join(os.path.dirname(__file__), "outputs")


def main():
    if not os.environ.get("SKILL_AUDIT_ROOT"):
        print("缺少 SKILL_AUDIT_ROOT：请指向真实资产库目录。未配置即停止，不生成样本数据。", file=sys.stderr)
        return 2
    wf = AuditorWorkflow()
    out = wf.run()
    summary = out["summary"]
    report = out["report"]

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "audit_report.md"), "w", encoding="utf-8") as f:
        f.write(report)
    with open(os.path.join(OUT_DIR, "run_summary.json"), "w", encoding="utf-8") as f:
        json.dump({
            "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
            "scope": wf.au.scope["meta"],
            "summary": summary,
            "stage_log": out["log"],
            "findings": [
                {"rule_id": x.rule_id, "level": x.level, "dim": x.dim,
                 "title": x.title, "evidence": x.evidence,
                 "remediation": x.remediation, "targets": x.targets}
                for x in wf.au.findings
            ],
        }, f, ensure_ascii=False, indent=2)

    # 控制台摘要
    print("=" * 60)
    print("Skill 资产体检 · 代码审查去除冗余 — 实跑结果")
    print("=" * 60)
    for line in out["log"]:
        print(line)
    print(f"\n资产总数：{summary['asset_count']}（技能 {summary['skill_count']} / 导出 {summary['top_export_count']} / 垃圾 {summary['junk_count']}）")
    print(f"问题总数：{summary['finding_count']} ｜ 红 {summary['by_level']['red']} · 黄 {summary['by_level']['yellow']} · 蓝 {summary['by_level']['blue']}")
    ls = summary.get("license_summary", {})
    if ls:
        print(f"许可证：覆盖 {ls.get('total')} / 缺证 {ls.get('null')} / GPL {ls.get('gpl')} / 宽松 {ls.get('permissive')}")
    print("\n红级明细：")
    for x in wf.au.findings:
        if x.level == "red":
            print(f"  [{x.rule_id}] {x.title} → {x.evidence}")
    print(f"\n产物：{OUT_DIR}/audit_report.md , {OUT_DIR}/run_summary.json")
    return out


if __name__ == "__main__":
    sys.exit(main() or 0)
