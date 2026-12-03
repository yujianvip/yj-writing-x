# Facebook Page

独立流程读取 [yj-writing-facebook-page](../../../yj-writing-facebook-page/SKILL.md)，共用总技能事实底稿与目录发现机制。

- ID：facebook-page；语言：zh-CN，专有名词保留原文；format：post；title_role：opening；形态：Page 图片帖。
- 解释 AI 资讯、ComfyUI 和工具用途；推荐开头及两个备选，正文说明用途、依据、条件和限制，不编造亲测或团队身份。
- 编辑目标：开头约 15–40 汉字，资讯 200–450 字，用途解读 350–700 字；非官方硬上限。封面文字约 6–16 字，标签默认 0–3 个或 []。
- 默认按卖点制作方形实际图片，首图兼封面；缺图仍交付文案，阻塞图片帖上传。body 含开头，tags 独立，另存最终 caption TXT；沿用 schema_version=1.0 加 upload 扩展。
- 第一期，SAU/Postiz 图文自动链优先，但本技能仅本地草稿。SAU 命令 facebook-page，Postiz provider facebook；不与个人主页、Group、Story、Reels 混用。
- SAU 有 --page/--schedule/--result；当前定时要求北京时间且提前超过 2 小时，无 draft/prepare-only。Postiz 文档支持 schedule/draft，本机部署未验证，不在写作时创建远程草稿或排期。
- Page 名称、Page ID、Postiz integration ID 分开记录；主体、权限、声明、素材或排期不明时 blocked，不能默认当前主体或降级立即发。
- 暂无真实素材样稿验收或发布实测；新增配置后总技能未指定平台时按原机制包含本平台，不改变公共流程。
