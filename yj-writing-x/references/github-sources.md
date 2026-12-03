# GitHub 来源与合并取舍

> **来源分类（2026-11-04）**：本文件含历史研究记录。通用写作、排版、制图和上传项目均不计入“本平台专属写作 Skill”数量；高 Star 不等于平台写作适配。维护时按 [写作来源判定](../../yj-writing/references/writing-source-policy.md) 逐条核对具体 SKILL.md。

## 2026-11-04 X 专项写作复核

GitHub 仓库页当日显示的 Star 快照为仓库热度，不代表单个 Skill 的效果。仅阅读下列写作文件，不安装外部脚本或接入其发布服务。

| 专项仓库与已读文件 | 仓库 Stars | 本项目采用的写法 | 不采用的部分 |
|---|---:|---|---|
| [sergebulaev/x-skills：Post Writer](https://github.com/sergebulaev/x-skills/blob/main/skills/x-post-writer/SKILL.md) | 167 | 单帖一个观点、按任务选择钩子、审阅首句和自然表达 | Publora 发布、以钩子公式保证流量、直接套用英文阈值 |
| [Jakeschincariol/x-agent-skill：x-post](https://github.com/Jakeschincariol/x-agent-skill/blob/main/skills/x-post/SKILL.md) 与 [voice 模板](https://github.com/Jakeschincariol/x-agent-skill/blob/main/templates/voice.md) | 67 | 以账号自身样本形成语气、检查首句具体性；本项目落实在 [账号语气](account-voice.md) | 把启发式评分当流量预测；在没有本账号样本时假称已提炼语气 |
| [shannhk/viral-x-posts：SKILL.md](https://github.com/shannhk/viral-x-posts/blob/main/SKILL.md) | 12 | 按任务选择提问、判断、清单或案例结构 | “外链改放回复”“固定频率重发”及未经独立验证的算法倍率 |

以上 3 个都是 X 专项写作项目；一个仓库内有多个 Skill 时只取写作与语气部分。`baoyu-post-to-x`、Postiz 与 SAU 属上传交接来源，不计为 X 写作参考。原研究表保留历史核验记录；其中被后续证据推翻的采用结论，以本节为准。


2026-11-01 使用未认证 GitHub REST API `https://api.github.com/repos/{owner}/{repo}` 读取 stargazers_count；时间为 Asia/Shanghai。Stars 是动态快照，不代表规则正确性或内容效果。只阅读公开资料，不安装或执行来源仓库脚本。

| 仓库与 API | stars / 核验时间 | 已读材料 | 优点 | 局限与迁移边界 | 合并理由 |
|---|---:|---|---|---|---|
| [ComposioHQ/awesome-claude-skills](https://github.com/ComposioHQ/awesome-claude-skills) · [API](https://api.github.com/repos/ComposioHQ/awesome-claude-skills) | 78,485 / 21:33:29 +08:00 | [content-research-writer](https://github.com/ComposioHQ/awesome-claude-skills/blob/master/content-research-writer/SKILL.md) | 先研究、管理引用、优化开头并保持作者语气 | 通用长文工作流，不是 X 专属限制；示例经历和数字不能直接拿来写稿，频繁确认不适合目标已明确任务 | 采用事实底稿、证据分类、开头与正文一致性；省去机械逐段确认 |
| [JimLiu/baoyu-skills](https://github.com/JimLiu/baoyu-skills) · [API](https://api.github.com/repos/JimLiu/baoyu-skills) | 27,145 / 21:33:29 +08:00 | [baoyu-post-to-x](https://github.com/JimLiu/baoyu-skills/blob/main/skills/baoyu-post-to-x/SKILL.md) | 区分短帖、媒体与 Articles，注意浏览器和素材的实际状态 | 主要是发布操作技能，不是英文写作准则；浏览器/CDP、登录和发布步骤不在本任务授权内，不能搬过来执行 | 借鉴形态分离、媒体顺序与交付/发布分离；保留普通帖和 thread，排除 Articles 与自动发布 |
| [gitroomhq/postiz-app](https://github.com/gitroomhq/postiz-app) · [API](https://api.github.com/repos/gitroomhq/postiz-app) | 40,509 / 21:33:30 +08:00 | [X provider](https://github.com/gitroomhq/postiz-app/blob/main/libraries/nestjs-libraries/src/integrations/social/x.provider.ts)、官方 API 文档 | X 专用设置、线程回复关系、媒体及声明字段可核对到代码 | main 会变化；本机只有部署仓库，不证明正在运行同版；工具长度与平台能力不完全等价 | 用于字段映射与阻塞清单，不借其接口存在推断上传已就绪 |
| [shannhk/viral-x-posts](https://github.com/shannhk/viral-x-posts) | 未单独核验 | [SKILL.md](https://github.com/shannhk/viral-x-posts/blob/main/SKILL.md)、[references/formulas.md](https://github.com/shannhk/viral-x-posts/blob/main/references/formulas.md)、[references/cheatsheet.md](https://github.com/shannhk/viral-x-posts/blob/main/references/cheatsheet.md) | 23 条即插即用爆款公式（单帖/线程/互动/媒体 4 类）、目标→公式映射、关键字符与链接规则、15 个钩子开头 | 基于 Leon(@Unfungible) 对爆帖的研究，是通用写作框架而非 X 官方限制；公式需按本技能事实底稿与平台规则改写 | 采用公式分类与关键规则作为写作方法参考，写入 [x-writing-functions.md](x-writing-functions.md)；不照搬为发布保证 |
| [sergebulaev/x-skills](https://github.com/sergebulaev/x-skills) | 未单独核验（linkedin-skills 同族 400+★） | 9 技能中 7 个写作技能：Post Writer / Thread Builder / Humanizer / Hook Extractor / Reply Drafter / Repurposer / Content Planner | 语音引擎与 6 条强制语音规则、11 种钩子公式、AI 痕迹清除（4 类）、预发布审计、钩子提取器 | 含发布/账号/数据(Apify)依赖与 Publora 发布组件，不在本任务授权；算法权重按家族口径，非 X 官方 | 采用 6 条语音规则、AI 痕迹类型、钩子公式与审计清单；排除发布与数据依赖 |
| [nomastudioai/x-twitter-writer-claude-skill](https://github.com/nomastudioai/x-twitter-writer-claude-skill) | 未单独核验 | 仅见历史搜索摘要，仓库页抓取 404，未读到可核验的具体 SKILL.md | 不构成已验证写作来源 | 算法常量和外链惩罚缺少可复核原文 | 已撤销“采用加权打分与惩罚”的旧结论，不再写入功能整理 |
| [Rushik-Ghuntala/claude-code-skills](https://github.com/Rushik-Ghuntala/claude-code-skills) | 未单独核验 | 写作类技能：post-creator / thread-composer(5 架构) / viral-hook-generator(15 原型) / tweet-optimizer / engagement-prediction(0–100) / content-calendar / article-generator | 钩子原型、线程架构、基于 X 开源算法信号的改写、engagement 打分 | 含 MVP 调研/建站等非写作技能；打分模型为工具口径，非平台硬限制 | 采用钩子原型与线程架构作为结构参考；排除 MVP/建站部分 |
| [x-skills 家族](https://github.com/cellinlab/x-skills)（cellinlab / rockyzhuo / DigitalNomad-Chat，同套 collect→filter→create→publish） | 未单独核验 | create 技能的 5 种爆款风格与打分（热度4/争议2/价值3/相关1） | 5 种爆款风格分类（High-Value / Sharp Opinion / Trending Comment / Story Insight / Tech Analysis）作为角度 taxonomy | 整包偏素材收集→发布流水线，发布依赖 Playwright/浏览器；只取 create 写作部分 | 采用 5 种风格分类作为角度选择参考；排除收集/过滤/发布链路 |

（上表是早期研究记录，不能把失效链接、搜索摘要、算法猜测或上传工具计为已借鉴的 X 写作 Skill。当前可复核来源与采纳边界见本文件开头的专项复核；长度、媒体和声明仍以 `platform-rules.md` 与官方规则为准。）

## 本次核对结论

Postiz 文档的 thread 使用同一 posts 项内多个 value 元素；源码 comment 用 lastCommentId 或 postId 构造 in_reply_to_tweet_id。不能用多个顶层 posts 项假冒一条线程。源码声明最多 4 图或单视频，普通/标记 Premium 长度分别返回 280/4000，声明字段传入 X 请求，存在可选删除链接开关。API alt 字段存在并不证明 X provider 发送 alt。

SAU 本机 `sau_cli.py` 与 `sau_commands/*.py` 中未发现 twitter 入口，平台命令清单无 X 专用图文命令；不编造 `sau x upload-note`。本机 SAU HEAD=238d662，Postiz 部署 HEAD=dd4969e，两者存在其他线程未提交改动，只读检查。部署交接称容器尚未启动，索引称 X 账号验证未完成；均为历史记录，不是此次实时探测结果。

## 维护入口

- [X 长度规则](https://docs.x.com/fundamentals/counting-characters)、[twitter-text](https://github.com/twitter/twitter-text)：用于实际加权验证，不以 star 替代测试。
- [Postiz X 设置](https://docs.postiz.com/public-api/providers/x)、[创建帖子](https://docs.postiz.com/public-api/posts/create)、[上传文件](https://docs.postiz.com/public-api/uploads/upload-file)：用于后续独立适配，不在写作阶段调用。
- 本技能为依据上述结构与接口事实重新编写的中文指令，未复制实现代码。未来若复制代码或资源，先检查具体版本许可证并保留所需声明。
