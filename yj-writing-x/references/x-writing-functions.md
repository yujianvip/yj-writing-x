# X 写作功能整理（来自 GitHub 公开 skill 的研究汇总）

> 用途：为 `yj-writing-x` 的中文写作提供可参考的方法论。原始来源多为英文生态，钩子 / 结构 / 自检思路可直接迁移，但**字符类阈值需按中文加权换算**（CJK 每字约计 2 个单位，280 单位约合 140 个汉字，英文“250 字符”对应约 125 字），语言类规则需换为中文对应项（如 AI 标记词、破折号）。
> 所有内容均为**通用写作研究引用**，不是 X 官方强制限制；实际长度 / 媒体 / 声明仍按 `platform-rules.md` 与官方加权规则核验。默认交付为中文全稿，见根目录 `AGENTS.md` 语言约定。
> 来源与取舍见 [GitHub 来源与合并取舍](github-sources.md)。

## 按功能归类

### 1. 钩子生成（Hook）
- **11 种钩子公式**（sergebulaev `references/hook-formulas.md`）：骨架 + 目标标签（回复 / 转发 / 收藏）。
- **15 种钩子原型**（Rushik `viral-hook-generator`）。
- **15 个即贴钩子开头**（shannhk `references/cheatsheet.md`）。
- **钩子提取器**（sergebulaev `Hook Extractor`）：把任意爆款推文 / 线程逆向成钩子，映射到公式并返回空白模板，用于模仿自家风格。

### 2. 单帖写作（Single tweet）
- **目标 → 公式映射**（shannhk）：品牌认知 → Story Hook / Earned Secret / Named Framework；互动 → Fill-in-the-Blank / This or That / Polls / Advice Request；权威 → Contrarian Take / Hot Take / Bold Statement；价值 → Value Thread / Curated Resources / Case Study；共鸣 → Relatable Observation / Question Hook。
- **6 条语音规则**（sergebulaev，所有写作技能强制继承）：
  1. em dash / 中文破折号（——）每帖 **≤ 1**（密度才是 AI 痕迹，不是字符本身）；
  2. 专有名词首字母永远大写；
  3. 单帖出现 **≥ 3 个** AI 标记词（英文：leverage / significant / streamline / foster；中文：赋能 / 助力 / 显著提升 / 深度融合 / 闭环 / 一站式）即判 AI 重写；
  4. 具体数字 > 形容词（"2.4x" 胜过 "way better"）；
  5. 一帖一个观点，普通短帖首行说清核心对象与变化，不靠悬念藏住事实；
  6. 280 加权单位 / 0–1 hashtag / 0–1 emoji（中文按每字 2 单位，约合 140 字）。
- **外部仓库的写作建议**（shannhk）：偏好较短正文、具体数字和少量标签。其“主帖不放外链、改放首条回复”“固定日更与重发周期”属于运营假设，本项目不采纳为写作或发布规则。来源链接按 `platform-rules.md` 的内容需要和入口核验处理；不得因推测的流量损失隐藏必要来源。

### 3. 线程写作（Thread）
- **5 种线程架构**（Rushik `thread-composer`）：清单体、故事体、好奇缺口体、how-I 拆解体等。
- **7-Part Viral Structure**（shannhk）。
- **结构规则**（sergebulaev）：第 1 条 = 承诺 + 开放循环；结尾求转发；发布由工具按句边界拆成 `(1/N)`。
- **通用规则**：研究原文为 4–8 条；**本项目取 3–5 条**（信息点多时可到 6 条），以 `SKILL.md` 与 `platform-rules.md` 为准。每 3–4 条配图；每条独立可理解、顺序承接，不机械截字拆帖。

### 4. 风格 / 角度分类（Style & angle）
- **5 种爆款风格**（x-skills 家族）：High-Value（数字 / 列表 / 可操作）、Sharp Opinion（反直觉 / 站队）、Trending Comment（快速反应 / 独特角度）、Story Insight（具体场景 / 反转 / 金句）、Tech Analysis（原理拆解 / 类比）。
- **23 公式分 4 类**（shannhk）：单帖 10 / 线程 5 / 互动 4 / 媒体增强 4。

### 5. AI 痕迹清除（Humanize）
- **4 类 AI 痕迹**（sergebulaev）：reveal bridges（揭示桥接）、staccato fragment stacks（断奏碎片堆叠）、stacked triads（三重堆叠）、performed sincerity（表演式真诚）。
- 按**单帖词簇密度**打分，而非全盘禁用某字符；诚实声明不承诺击败 AI 检测器。

### 6. 优化与自检（Optimize & self-check）
- X 专项写作 Skill 的首句检查可提示“没说清对象、缺具体信息、标题与正文脱节”；评分不是流量预测。
- 预发布审计检查最终待发文本的加权长度、事实限定、来源、标签、提及和图片信息。长度使用项目 `twitter-text` 实算。
- 先前从未能打开原仓库的搜索摘要抄入的算法权重及“外链使触达下降 30%–90%”没有可复核证据，已撤出本项目写作依据。第三方发布频率、钩子分和互动分也不作为发布门槛。

### 7. 改写 / 跨平台（Repurpose）
- **Repurposer**（sergebulaev）：把 LinkedIn 帖 / 博客 / YouTube 脚本 / Newsletter 改成原生 X；重钩首行、重整到 280 或线程、剥离跨平台残留、跑 Humanizer。

### 8. 互动写作（Engagement）
- **Reply Drafter**（sergebulaev）：为任意推文 URL 起草回复或增值引用推文（quote tweet）。
- 互动公式：Fill-in-the-Blank、This or That、Polls、Advice Request、Relatable Observation。

### 9. 内容规划（Planning）
- **Content Planner / content-calendar / weekly rhythm**：周计划含单条 / 线程配比、每日钩子、发布时间、回复目标、目标组合平衡检查（sergebulaev、shannhk、Rushik）。

## 与本技能现有写法的对应关系
- 本项目 `yj-writing-x` 已采用：只交单帖（不并行交付串文版本）、开头只拼一次（`title_role=opening`）、存文本 / 媒体 / 长度状态、X 官方加权规则作为核验依据、用 `tools/calc_x_length.js`（官方 twitter-text）实测长度并写 `verified`，确实跑不了才标 `length_status=unverified`。
- 可直接借鉴的增量：6 条语音规则、AI 痕迹类型、5 种风格分类、钩子公式库、预发布审计清单。线程架构属其他仓库的做法，本项目不采用，仅作研究记录。
- **边界**：以上是 X 专项写作项目的方法参考，不能替代 X 官方长度、媒体和声明规则，也不能保证流量。账号历史样本与语气维护见 [账号语气](account-voice.md)。
