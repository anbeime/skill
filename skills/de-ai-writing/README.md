# de-ai-writing（中文写作 AI 味识别与打分）

复刻自 `makarkee/de-ai-writing`。原仓库 80 star，2027-01-02 实读，未声明许可证。本目录为合规适配副本，供内部安装与改写使用。商用或对外分发前须向原作者确认授权。

## 能做什么

给中文文章按 23 项分级特征（F01 到 F23）做 10 分制打分，定位原句并给出扣分明细。作者确认后按高分项优先改写，改完复评。只要报告时输出结构化诊断。F23 句长均匀度只报告，不强改。

## 安装

方式一适合 Claude Code、Cursor 这类支持 Agent Skills 规范的客户端。运行 `npx skills add makarkee/de-ai-writing` 即可把上游两个技能一起装进来。

方式二直接复制本仓库目录。把 `skills/de-ai-writing/` 放进 `~/.claude/skills/`，或放进项目根目录的 `.claude/skills/`。WorkBuddy 用户把 `SKILL.md` 放进 `~/.workbuddy/skills/de-ai-writing/`。

方式三给 Gemini、ChatGPT 或其他工具用。打开 `SKILL.md`，导入技能面板，或者把正文粘进自定义指令。

## 适配说明

正文里的中文直角引号全部换成反引号，避免开放平台把引号内容误判成团队成员资源引用。23 项特征库、10 分制权重、两步分支和改写红线与原作一致。

## 用法

把中文稿件和一句测 AI 味的要求一起发给 Agent。想直接改稿就说按高分项改并复评，只要评分就说只要诊断报告。
