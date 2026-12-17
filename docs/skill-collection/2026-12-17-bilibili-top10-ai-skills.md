# 2026 年 B 站盘点：GitHub 十大「离谱」AI Skill（已核实）

> **来源**：B站 UP 主「薛定谔船长」《2026年GitHub十大「离谱」AI Skill！第一名33万星》· [BV1CsCDzgEXC](https://www.bilibili.com/video/BV1CsCDzgEXC) · 时长 9:23 · 发布 2026-12-14 18:30
>
> **提取方式**：2026-12-17 下载音频 → 本地 faster-whisper（small）转写 → 按「名字 + 星数 + 描述」在 GitHub 逐一反查仓库 → GitHub API 核实星数/许可证/最近推送时间（2026-12-17 18:00 CST）
>
> **核实结论**：视频按 Star 从低到高排名，实测量级与口播一致，10/10 对上。

## 榜单总表

| # | 项目 | 仓库 | 一句话 | 视频口播 | GitHub 实测 ★ | License |
|---|---|---|---|---|---|---|
| 1 | Superpowers | [obra/superpowers](https://github.com/obra/superpowers) | 给 AI 装刹车：先想清楚再动手 | 33 万+ | **339,410** | MIT |
| 2 | Graphify | [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) | 把代码/文档变成可查询知识图谱 | 近 16 万 | **161,918** | Apache-2.0 |
| 3 | Caveman（原始人 Skill） | [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | 剥掉废话，只说核心短句，省 token | 12.6 万+ | **127,166** | Apache-2.0 |
| 4 | Agent-Reach | [Panniantong/Agent-Reach](https://github.com/Panniantong/Agent-Reach) | 给 AI 装眼睛：读/搜社媒与视频站 | 近 12 万 | **121,571** | MIT |
| 5 | OpenMontage | [OpenMontageInc/OpenMontage](https://github.com/OpenMontageInc/OpenMontage) | 给 AI 一整套视频制作工作室 | 近 8.7 万 | **89,164** | AGPL-3.0 |
| 6 | diagram-design | [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) | 专业图解设计，54 种图解类型 | 8 万+ | **82,597** | MIT |
| 7 | Humanizer | [blader/humanizer](https://github.com/blader/humanizer) | 用 Wikipedia 的 AI 写作特征清单去 AI 味 | 8 万+ | **81,645** | MIT |
| 8 | CLI-Anything | [HKUDS/CLI-Anything](https://github.com/HKUDS/CLI-Anything) | 给传统软件生成 CLI + Skill，让软件 Agent 原生 | 7 万+ | **74,255** | Apache-2.0 |
| 9 | 女娲.skill（nuwa-skill） | [alchaincyf/nuwa-skill](https://github.com/alchaincyf/nuwa-skill) | 蒸馏任意名人的思维方式 | 约 4 万 | **40,636** | MIT |
| 10 | Distilly（原 同事.skill） | [titanwings/distilly](https://github.com/titanwings/distilly) | 把一个人的经验/习惯蒸馏成可复用 Skill | 2.7 万+ | **27,214** | MIT |

> 实测星数为 2026-12-17 18:00（CST）GitHub API 返回值。视频口播为 12-14 录制时口径，差额为自然增长（如 OpenMontage 8.7 万 → 8.9 万）。

## 逐条笔记

### 1. Superpowers — 339,410★ · MIT
- **仓库**：<https://github.com/obra/superpowers> · 30,226 fork · 最近推送 2026-12-16
- **视频时间**：07:26
- **视频要点**：面对「AI 没懂就开干、干半天推倒重来」，它给 AI 建一套更严格的开发流程——先确认需求 → 讨论方案 → 拆解任务 → 分步执行 → 测试与审查 → 发现问题及时修正。简单任务不必走全套；大型项目多花几分钟把需求聊清楚更划算。
- **定位**：An agentic skills framework & software development methodology（agentic 技能框架 + 软件开发方法论）。

### 2. Graphify — 161,918★ · Apache-2.0
- **仓库**：<https://github.com/Graphify-Labs/graphify> · 15,639 fork · 最近推送 2026-12-16
- **视频时间**：06:25
- **视频要点**：把代码库、文档、SQL schema、配置、PDF 等转成一张可查询的知识图谱，AI 提问时按图谱定位信息，不用反复翻文件，减少无意义 token 消耗。
- **适合**：大量代码、文档、学习资料的用户。

### 3. Caveman（原始人 Skill）— 127,166★ · Apache-2.0
- **仓库**：<https://github.com/JuliusBrussee/caveman> · 7,445 fork · 最近推送 2026-12-16
- **视频时间**：05:33
- **视频要点**：把 AI 的礼貌语和修饰词全剥掉，逼它像原始人一样只说核心短句；分「普通 / 标准 / 原始人 / 极限压缩」多档。项目早期测试称部分对话任务输出 token 平均减少约 65%。
- **口径**：视频口播 12.6 万+，2026-12-17 实测 127,166，为自然增长。

### 4. Agent-Reach — 121,571★ · MIT
- **仓库**：<https://github.com/Panniantong/Agent-Reach> · 11,028 fork · 最近推送 2026-12-12
- **视频时间**：04:46
- **视频要点**：整合各平台信息获取工具，让 AI 能搜帖子、读评论、取视频字幕；覆盖 Twitter/X、Reddit、YouTube、B站、小红书等，不用单独买平台的付费 API。

### 5. OpenMontage — 89,164★ · AGPL-3.0
- **仓库**：<https://github.com/OpenMontageInc/OpenMontage> · 12,189 fork · 最近推送 2026-12-16
- **视频时间**：03:55
- **视频要点**：让 AI 接管整个视频制作流程——调研 → 写脚本 → 找素材 → 生成画面 → 配音配乐 → 字幕 → 剪辑渲染；覆盖科普讲解、纪录片、产品宣传片、科幻预告片等形态。可调商业模型也可用开源工具+免费素材（商业模型仍需额外额度/积分）。
- **口径说明**：口播「12 个工作流、100+ 工具、700+ 技能」来自视频，未逐项实测。

### 6. diagram-design — 82,597★ · MIT（仓内已收录）
- **仓库**：<https://github.com/cathrynlavery/diagram-design> · 5,680 fork · 最近推送 2026-12-16
- **视频时间**：03:03
- **视频要点**：内置 54 种专业图解类型（流程图、时间线、数据图表、系统框架图、立体结构拆解图等），按内容自动选型、布局、配色、排版；可给公司网址按品牌色与字体生成；浏览器打开，可导出 SVG / PNG / PDF。
- **本仓状态**：`skills/diagram-design/` 已 vendoring 上游仓库（2026-12 前收录）。

### 7. Humanizer — 81,645★ · MIT
- **仓库**：<https://github.com/blader/humanizer> · 6,492 fork · 最近推送 2026-12-13
- **视频时间**：02:15
- **视频要点**：把 Wikipedia 编辑团队总结的「AI 写作特征清单」做成 Skill，识别滥用排比、空洞形容词、「不是…而是…」、刻意升华主题等套路，在保留原意的前提下让文字更像人写的。
- **缺点**（视频提到）：可能把精心提炼的句子改得没冲击力。另有汉化版 [op7418/Humanizer-zh](https://github.com/op7418/Humanizer-zh)（约 2.5 万★，未核实）。

### 8. CLI-Anything — 74,255★ · Apache-2.0
- **仓库**：<https://github.com/HKUDS/CLI-Anything> · 6,817 fork · 最近推送 2026-11-20
- **视频时间**：01:29
- **视频要点**：香港大学数据智能实验室（HKUDS）开源。不走「识别屏幕 + 移动鼠标点按钮」路线，而是给传统软件生成 AI 擅长读写的命令行指令（并配套生成 Skill），让 AI 直接调用软件功能；最后可输出可二次编辑的工程文件。
- **官方站**：<https://clianything.cc/>

### 9. 女娲.skill（nuwa-skill）— 40,636★ · MIT
- **仓库**：<https://github.com/alchaincyf/nuwa-skill> · 5,114 fork · 最近推送 2026-12-10
- **视频时间**：00:53
- **视频要点**：给它一个名字（视频举例：查理·芒格、马斯克、物理学家费曼），它会研究这个人的著作、演讲、访谈等公开资料，提炼核心观点、思维模型和决策方法，封装成可被反复调用的 Skill——「蒸馏任何人的思维方式」。
- **备注**：同作者另有 [munger-skill](https://github.com/alchaincyf/munger-skill) 等单人蒸馏成果。

### 10. Distilly（原 同事.skill / Colleague Skill）— 27,214★ · MIT
- **仓库**：<https://github.com/titanwings/distilly> · 2,308 fork · 最近推送 2026-10-13 · 默认分支 `dot-skill`
- **视频时间**：00:24
- **视频要点**：从聊天记录、工作文档、邮件等资料里提炼一个人的专业知识、工作流程、判断方式甚至说话习惯，封装成可被 AI 反复调用的 Skill——网友戏称「炼化同事」。仓库已更名（原 colleague-skill → Distilly）。
- **备注**：仓库简介原话「Distilly — Distill how they think into reusable Skills for any Agent or Bot. Formerly Colleague Skill」。

## 核验方法（可复现）

1. 视频页元信息：`GET https://api.bilibili.com/x/web-interface/view?bvid=BV1CsCDzgEXC`（标题、简介、时长、发布时间）。
2. 音频转写：`playurl` 取音频流 → ffmpeg 转 mp3 → faster-whisper small 转写；英文艺名口播误差较大（如 "OpenMunus"→OpenMontage、"CiDiAnson"→CLI-Anything），按星数+描述反查对齐。
3. 仓库数据：`GET https://api.github.com/repos/{owner}/{repo}`（stargazers_count、forks_count、license.spdx_id、pushed_at）。
4. 结构化数据：`data/bilibili-top10-ai-skills-2026.json`。

## 仓内落地（vendoring）

10 个项目中 `diagram-design` 仓内已有（`skills/diagram-design/`，2026-10 收录）。其余 9 个已 vendoring 至 `skills/`：

| # | 仓内路径 | 上游 commit | License |
|---|---|---|---|
| 1 | `skills/superpowers/` | `522986dabe61` | MIT |
| 2 | `skills/graphify/` | `08d047a1e1e3` | Apache-2.0 |
| 3 | `skills/caveman/` | `c5fea1e0b4f1` | Apache-2.0 |
| 4 | `skills/agent-reach/` | `3bf3f00078d3` | MIT |
| 5 | `skills/openmontage/` | `ee02317c6c3e` | AGPL-3.0 |
| 7 | `skills/humanizer/` | `a7d8ee075f06` | MIT |
| 8 | `skills/cli-anything/` | `34f519533bc1` | Apache-2.0 |
| 9 | `skills/nuwa-skill/` | `f6bd92f972c7` | MIT |
| 10 | `skills/distilly/` | `0afc45c29c36` | MIT |

- 每个目录保留上游 `LICENSE` 与 `.source.json`（repository / ref / commit / license / starsAtVendor / sourceRank / vendoredAt）。
- 统一裁剪：`.github/`、`tests/`、`benchmarks/`、`evals/`、`worked/` 以及音视频/图片/二进制资产（`*.mp4 *.mov *.gif *.png *.jpg *.avif *.pdf *.zip *.exe *.bin ...`）。裁剪清单写在各 `.source.json` 的 `notes`。
- 登记：`data/local_skills.json` 的 `categories.收录开源技能`（11→20）、`skill_details` 新增 9 条、`metadata.total_skills` 97→106。
