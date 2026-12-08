---
name: skill-auditor
description: 给智能体做治理：扫描 Agent/Skill 资产库，四阶段清点、相似度去重、许可证与溯源质检、红黄蓝分级整改，输出带真实证据的体检报告与整改清单。纯本地静态分析、零外部 LLM 调用。
version: 0.2.0
author: TOPGO · 知易 Antinet
license: CC BY-NC 4.0
tags: [技能治理, 代码审查, 去重, 许可证, 溯源, 静态分析]
dependencies: [python3 (>=3.10)]
---

# Skill 资产体检官 · 代码审查去除冗余

## 任务目标

对企业 Agent / Skill 资产库做一次四阶段体检，识别重复能力、冲突许可证、冗余 Prompt / 代码、孤儿与垃圾目录，输出可复核的《体检报告 + 整改清单》。

## 使用方式

1. 指定真实资产库根目录：

```bash
export SKILL_AUDIT_ROOT=/path/to/your/skills
```

2. 端到端实跑：

```bash
python demo.py           # 产出 outputs/audit_report.md + run_summary.json
python tests/test_agent.py       # 25 条回归（规则门禁 / 去重 / 许可证矩阵 / 供应链 / 阶段熔断）
```

3. 也可用一句话驱动：

```
扫描我的 Agent / Skill 资产库，做一次完整的四阶段体检：清点资产 → 相似度去重 → 许可证与溯源质检 → 红黄蓝分级整改清单，输出 audit_report.md 和 run_summary.json。
```

## 输入（Input）

- `SKILL_AUDIT_ROOT`：真实资产库根目录（必填，不存在或为空即停止）。
- `data/scope.json`：扫描目标类型、垃圾目录规则、6 项阈值、11 条检测规则元数据。
- 资产库内 `SKILL.md` / `.source.json` / LICENSE / 依赖声明：去重、溯源、许可证判定依据。

## 输出（Output）

- `outputs/audit_report.md`：四阶段明细 + 红黄蓝分级整改清单，每条 finding 附真实证据与处置建议。
- `outputs/run_summary.json`：机器可读汇总（`generated_at` / `scope` / `summary` / `stage_log` / `findings`）。

## 核心逻辑（四阶段 Workflow）

| 阶段 | 处理 | 门禁 |
|---|---|---|
| S1 清点 | 扫描技能目录、顶层 `.skill` 导出、垃圾/孤儿目录 | 根目录可达且非空；资产清单非空 |
| S2 去重 | 名称相似度（difflib）+ 内容 sha256 + MinHash 语义近似 + 重复导出 | S1 已产出资产清单 |
| S3 质检 | SPDX 兼容矩阵、许可证缺证、`.source.json` 溯源、依赖供应链、Prompt 冗余 | S2 完成 |
| S4 整改 | 红/黄/蓝分级 + 证据对齐 + 报告渲染 | finding 数 > 0 |

## 检测规则（11 条）

红级：功能重叠、内容重复、许可证冲突、依赖版本冲突。
黄级：语义近似重复、许可证缺证、溯源缺失、重复导出、依赖未锁定、Prompt 冗余。
蓝级：垃圾/孤儿目录。

每条规则必须含 `id` / `dim` / `level` / `threshold` / `evidence` 模板，缺项由 `RuleRepository` 拒绝加载；每条 finding 必须带真实证据。

## 失败处理（Failure Handling）

- 未设置 `SKILL_AUDIT_ROOT`、目录不存在或为空 → 立即报错退出，**不生成演示样本、不编造数据**。
- 任一阶段门禁失败 → `StageGateError` 熔断，不产出半成品。
- 零问题（finding=0）→ S4 门禁拦截，视为异常。
- 无法判定许可证 → 标为「缺证」黄级，不猜测许可类型。

## 复用价值（Reuse Value）

- 治理对象是「治理智能体本身的资产」，元命题通用：任何维护 Skill / Agent 库的团队都可复用。
- 纯静态分析、零外部 LLM，数据不出域，适合企业内控与合规场景。
- 规则库是数据（`scope.json`），可按团队政策扩展，无需改引擎代码。

## 注意事项

- 本技能只读扫描，不修改资产库文件；整改建议由人执行。
- SPDX 兼容矩阵采用保守口径，边界情形需人工合规复核。
- 本仓采用 CC BY-NC 4.0 许可，非商用授权另行联系。
