---
name: akshare-quant-playbook
description: 免 Wind 与聚宽付费账号的 A 股量化研报因子复现、涨跌停一字板锁仓与双边印花税实盘级回测验真及 Python AST 未来函数静态扫描技能。
version: 1.0.0
author: weisssschnee
tags:
  - quant
  - a-share
  - akshare
  - backtesting
  - factor-investing
dependencies:
  - python>=3.10
license: MIT
---

# A 股量化因子复现与实盘级脱水回测验真 (akshare-quant-playbook)

## 任务目标
- **技能用途**：禁止大模型用纯自然语言臆测股票策略回测收益，强制委托给确定性 Python 回测与 AST 静态代码审计内核完成 A 股策略验真。
- **能力范围**：覆盖 A 股经典金工研报与 WorldQuant 风格量价因子复现、`lag=1` 次日成交、一字涨停排不进/一字跌停卖不出锁仓、停牌冻结、买卖非对称印花税扣减（买 5bp / 卖 15bp）、截面 Barra 市值与波动率正交剥离，以及 Python AST 未来函数行号扫描。
- **触发条件**：当用户要求回测 A 股选股或连板策略、排查量化代码中的未来函数（`shift(-k)` / `bfill` / 全样本归一化）、或生成策略脱水体检图表时触发。

## 使用方式
### 输入
- 待审计的本地 Python 量化策略文件路径或目录；
- 或需要验证的 A 股量价选股因子表达式与调仓周期参数。

### 输出
- 未来函数静态审计精确文件行号清单；
- 玩具回测（`lag=0` 零扣费无锁仓）与实盘级严苛锁仓扣费回测的年化收益、夏普比率、最大回撤对照指标及 `1920x1080` 诊断战报 PNG。

## 核心逻辑
### 步骤 1：获取或调用开源确定性回测引擎
在工作区拉取或调用完整 MIT 开源配套引擎仓库 `https://github.com/weisssschnee/akshare-quant-playbook-skill`：
```bash
git clone https://github.com/weisssschnee/akshare-quant-playbook-skill.git
cd akshare-quant-playbook-skill
pip install numpy pandas matplotlib akshare
```

### 步骤 2：执行 AST 未来函数静态扫描
在运行任何回测前，先对目标策略代码执行静态语法树扫描，拦截隐蔽偷价调用：
```bash
python playbook_cli.py --scan ./your_strategy_folder
```

### 步骤 3：运行 A 股涨跌停锁仓扣费回测与 Barra 剥离对照
调用统一命令行生成严苛交易制度约束下的净值曲线与 `1920x1080` 诊断长图：
```bash
python playbook_cli.py --demo
python playbook_cli.py --factor-table
```

## 注意事项
- 严禁将 `lag=0` 当根收盘价零滑点成交的回测夏普当作可交易实盘预期；
- 所有量价反转类因子在得出有效结论前，必须执行截面市值与波动率正交中性化残差检验，剔除小微盘贝塔暴露幻觉；
- 本技能输出仅供量化工程与学术方法论研究验证，不构成任何证券投资建议。

## 示例
用户请求：
```text
帮我扫描 ./my_factors 目录有没有未来函数，并用 A 股真实涨跌停锁仓和印花税规则跑一轮多因子脱水基准图。
```

Agent 执行命令序列：
```bash
python playbook_cli.py --scan ./my_factors
python playbook_cli.py --demo
```
