---
name: health-vietnam-lab-interpreter
description: Interpret routine clinical lab results (HbA1c, lipid panel, CKD-EPI 2021 eGFR, FIB-4 liver fibrosis, HOMA-IR/TyG, and SI mmol/L vs mg/dL conversions) using Health Vietnam's peer-reviewed calculators and zero-auth Remote MCP server.
version: 1.0.0
author: healthvietnam
tags:
  - healthcare
  - clinical-calculators
  - lab-results
  - mcp
license: CC-BY-4.0
---

# Health Vietnam Lab Result Interpreter

基于 [Health Vietnam](https://healthvietnam.com) 循证医学知识库与零鉴权 Remote MCP 的临床检验指标解读与单位换算技能。

## 任务目标

- 本技能用于：帮助用户解读常见临床检验指标（血糖与糖化血红蛋白 `HbA1c`、血脂四项、肾功能 `CKD-EPI 2021 eGFR`、肝纤维化 `FIB-4`、胰岛素抵抗 `HOMA-IR / TyG` 及 SI `mmol/L` ↔ `mg/dL` 单位换算）。
- 能力包含：零鉴权 Remote MCP 工具调用（`https://healthvietnam.com/mcp`）、临床标准方法学说明、以及 15 语言（8 个在线网页版 + 7 个门户语言，含简体中文 `zh`）循证医学参考指引。
- 触发条件：当用户提供体检/化验单数值并希望获得通俗的循证科普解读、单位换算或临床评分计算时使用。

## 使用方式

支持通过 Zero-Auth Remote MCP 端点直接接入，或通过 Skills CLI 安装全套 5 项健康与营养技能。

### 连接 Remote MCP（无需 API Key）

```json
{
  "mcpServers": {
    "health-vietnam": {
      "url": "https://healthvietnam.com/mcp"
    }
  }
}
```

或安装完整 5 个健康与营养 Agent Skills：

```bash
npx skills add healthvietnam/healthvietnam.com
```

### 输入参数（通过 `calculate_health_metric`）

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| tool | string | 是 | 指标工具标识（如 `hba1c`、`lipid`、`egfr`、`fib4`、`homa-ir`、`bmi`） |
| inputs | object | 是 | 检验指标数值与单位（如 `mmol/L` 或 `mg/dL`） |
| lang | string | 否 | 输出语言（支持 `zh`、`en`、`vi`、`th`、`id`、`lo`、`km`、`my`） |

### 输出

返回结构化计算结果、对应的临床标准（如 `CKD-EPI 2021`、`ADAG`、`WHO Asia-Pacific`）及权威参考指南链接。

```json
{
  "tool": "hba1c",
  "clinicalStandard": "ADAG (28.7 * A1C - 46.7)",
  "eag_mg_dl": 131,
  "eag_mmol_l": 7.3,
  "canonicalUrl": "https://healthvietnam.com/zh/tools/hba1c"
}
```

## 核心逻辑

执行检验单解读时按以下三步核对单位、调用无状态公式工具并结合临床局限性提示。

### 步骤 1: 确认检验单单位

医院化验单在中国、越南及东南亚地区通常采用国际单位制（`mmol/L`、`µmol/L`），而部分系统采用 `mg/dL`。计算前必须先核对单位，不确定时可调用 `get_clinical_methodology` 查询字段要求。

### 步骤 2: 调用无状态临床计算工具

调用 `calculate_health_metric` 获取精确结果，避免心算误差，并保留返回的 `clinicalStandard` 与公式版本。

### 步骤 3: 结合科普指南与局限性说明

调用 `search_medical_guides` 检索对应的科普文章，说明指标局限性（例如：甘油三酯 `≥ 400 mg/dL` 时 Friedewald LDL 公式不适用；慢性肾病需持续 3 个月以上评估；贫血或妊娠会影响 `HbA1c` 准确性）。

## 注意事项

- 本技能仅提供循证医学科普与信息参考，**不构成医疗诊断或治疗建议**。
- 检验单上印制的**本院实验室参考区间优先于通用阈值**。
- 若用户出现胸痛、呼吸困难、意识改变等急危重症信号，应立即建议就医急诊。

## 示例

以下示例展示如何结合单位换算、循证公式及指南链接回答常见检验指标咨询。

### 示例 1: 解读糖化血红蛋白与血脂

**输入:**
```text
我的 HbA1c 是 6.2%，空腹甘油三酯 2.1 mmol/L，请帮我换算并做科普解读。
```

**输出:**
```text
- HbA1c 6.2% 对应平均血糖 (eAG) 约 131 mg/dL (7.3 mmol/L)（ADAG 公式）。
- 甘油三酯 2.1 mmol/L ≈ 186 mg/dL，建议结合非 HDL-C、饮食与复查情况咨询医生。
- 参考指南：https://healthvietnam.com/zh/tools/hba1c
```
