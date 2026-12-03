# X（Twitter）输出与上传约定

核验日期：2026-11-01。内部契约 x-1.0，沿用总技能 schema_version=1.0，加 upload 扩展。不是 Postiz 原生请求，尚未开发导入适配器。默认只落本地文件。

## 文件与组装

保存至 `outputs/YYYYMMDD-选题简称/`，新任务重名加序号，返修先读原稿。

| 文件 | 内容 |
|---|---|
| 事实底稿.md | 中文事实、事件日期、证据类别、来源、用途、条件及缺口 |
| x.md | 中文推荐开头、两个备选、完整单帖、一条中文封面文字；中文审稿备注另列 |
| x-body.txt | 单帖 UTF-8 最终发送文本，不加审稿标题或额外末尾换行 |
| 内容包.json | 公共来源与平台记录；每个 platform_id 只记一条记录，`format` 固定为 `post` |
| images/ + 图片清单.json | 按本条内容选择实际封面、证据图或解释图；单帖最多 4 个媒体项，不为凑卖点强制合成网格卡 |

单帖 `format=post`、body 为完整正文、posts=[]。title 为正文的精确开头，title_role=opening，不单独拼接 title。封面、备选、内部备注不进入 TXT。

一个平台只放一条记录：`format="post"`、`content_kind="text_post"`、`content_files=["x-body.txt"]`，`upload.media` 与 `length_checks` 各一项。同一平台出现两条记录时 `yj-writing/scripts/handoff.py` 会直接报错（“请先为同一平台选定一个版本”），这是刻意设计，不得绕过或改脚本；正常流程只出一条，不会触发。

tags 保存不带 # 的中文标签（专有名词保留原写法），去重，不含空白。正文原始字符串不额外重复写 tags；导出单帖在末尾加两个换行和空格分隔的 #标签。若标签已是正文语义的一部分，则 tags 留空，防止重复。需要公开展示且发布入口已核验可用的来源直链放在本条正文；入口未核验时只在事实底稿保存，并把来源展示缺口写入审稿备注与 `blocking_reasons`，不能标记上传就绪。计数必须在标签、声明和来源全部组装之后。TXT 与最终 content 逐字一致。

## 内部 JSON 示例

以下是纯文本单帖结构示例，没有素材事实或账号验证，不是可发请求。实际写作填真实时间、来源和文件；不沿用示例核验状态。

```json
{
  "schema_version": "1.0",
  "topic": "ComfyUI 工作流选用",
  "created_at": "2026-11-01T21:35:00+08:00",
  "primary_audience": "普通 AI 使用者",
  "sources": [],
  "platforms": [{
    "platform_id": "x",
    "language": "zh",
    "status": "needs_verification",
    "format": "post",
    "title_role": "opening",
    "title": "先想清楚要什么结果，再挑 ComfyUI 工作流。",
    "alternate_titles": ["你的下一个 ComfyUI 工作流该交付什么？", "从项目需要的成品倒推工作流。"],
    "body": "先想清楚要什么结果，再挑 ComfyUI 工作流。决定前先看它写明的输入、输出和依赖，缺哪项就写缺哪项，不要凭印象补。",
    "posts": [],
    "cover_text": "先定结果再挑流程",
    "tags": [],
    "source_ids": [],
    "review_notes": ["结构示例，非真实素材验收稿"],
    "upload": {
      "contract_version": "x-1.0",
      "target": "postiz",
      "content_kind": "text_post",
      "content_files": [],
      "media": [],
      "identity": {"handle": null, "x_user_id": null, "status": "unverified"},
      "postiz": {
        "provider": "x",
        "integration_id": null,
        "post_type": "post",
        "who_can_reply_post": "everyone",
        "community": "",
        "made_with_ai": null,
        "paid_partnership": null,
        "remote_media": [],
        "deployment_verified": false,
        "strip_links_status": "unverified"
      },
      "length_checks": [{"post_index": 1, "length_status": "unverified", "weighted_length": null, "valid": null, "calculator_version": null, "checked_at": null}],
      "schedule_at": null,
      "timezone": "Asia/Shanghai",
      "declarations": {"ai_assisted_text": true, "ai_generated_images": false, "commercial_relationship": null, "rights_status": "unverified", "platform_requirement_status": "unverified"},
      "readiness": "blocked",
      "blocking_reasons": ["账号与本机部署未核验", "未生成正文文件且未执行加权计算", "声明及商业关系待核验", "未实现上传适配器"],
      "publish_authorized": false
    }
  }]
}
```

sources 每项含 id、url、title、published_at、checked_at；未知日期和本地 URL 用 null。source_ids 必须指向存在的来源。status 仅 draft/needs_verification，readiness 仅 blocked/ready_for_review，后者不是发布授权。publish_authorized 默认为 false，不可修改 JSON 来代替用户授权。

content_kind 为 text_post 或 image_post。图片记录含 post_index（固定 1）、index（该帖内 1 基附件序号，1–4）、path（真实 Windows 绝对路径）、alt（描述已有图的中文文本，写清该图用途和信息）、source、rights_status、ai_generated（布尔或 null）。缺图用 []，不伪造路径。纯文字不因 media=[] 阻塞；明确图片帖缺图则阻塞。图片按阅读顺序编号，附件总数不超过 4。

## Postiz 映射

依据 [X settings](https://docs.postiz.com/public-api/providers/x)、[Create Post](https://docs.postiz.com/public-api/posts/create) 和 [X provider 源码](https://github.com/gitroomhq/postiz-app/blob/main/libraries/nestjs-libraries/src/integrations/social/x.provider.ts)。本机部署版和账号权限待核验，以下只供后续适配。

| 内部字段 | POST /public/v1/posts 映射 |
|---|---|
| postiz.integration_id | posts[0].integration.id；是工具集成 ID，不是 X handle 或用户数字 ID |
| 最终单帖文本 | posts[0].value[0].content；普通帖按纯文本，不能提交审稿 Markdown 或完整 HTML |
| 远程媒体 | 对应 value[0].image 中的 id/path；保持 index 与顺序，不能用 C:\ 路径冒充服务器 URL |
| provider/post_type | settings.__type="x"，settings.post_type="post"；单帖不用 article |
| 回复范围 | settings.who_can_reply_post；草稿默认 everyone，用户要求收窄时保留意图；文档枚举 following、mentionedUsers、subscribers、verified，实际权限需验证 |
| 社区 | settings.community；默认空，不自动选择社区。用户指定时核对完整 X Community URL 与权限 |
| 声明 | settings.made_with_ai、settings.paid_partnership 为布尔；内部 null 是待核验，不能直接发送或偷偷转 false |
| 标签 | 已拼在 content 的 #标签；API 顶层 tags 是工具标签，默认 []，不是 hashtag 字符串数组 |
| 排期 | 用户 schedule_at 存带时区 ISO 8601；后续授权执行时 type=schedule，date 转 UTC。未知时区/过期/失败不得降级 now |
| title / cover_text | 不额外映射；普通帖无独立标题或封面，不套 article_title/article_cover |

文件上传接口为 [POST /public/v1/upload](https://docs.postiz.com/public-api/uploads/upload-file)，multipart file；只有后续获授权真实上传后才能记录回传 id/path，本次不执行。remote_media 按 post_index/index 对应回执，不能伪造上传成功。

API 支持 now/schedule/draft，draft 仍存入远程系统；本地写作不发送任何一种。文档 schema 要求 date，未来执行端按实际版本核验，不因 draft 就发送缺字段请求。shortLink 默认 false，保留来源直链；另需检查部署的 STRIP_LINKS_FROM_X_POSTS，避免内容被删链接。

上游回复能力不影响本技能：单帖不产生串接关系。本技能不执行查询、重试、删除或发布。Postiz 返回 postId 仅表示工具记录，不证明 X 已公开成功。

API 接收 alt，但当前文档支持清单不含 X，本次 X 源码未确认 alt 传递；已有 alt 可供审稿保留，不声称已上传。AI/商业声明虽有上游传递代码，仍须核验实际部署与适用规则，不把工具默认 false 当成内容事实。

## SAU 与本地检查

本机 SAU 命令入口未发现 X 短文/图片命令；不映射其他平台 upload-note，也不增加上传代码。本机 Postiz 仅部署仓库，未启动或账号不可用不妨碍交文案，但阻塞上传准备。

交付前解析 JSON、检查来源引用、中文字段与专有名词一致、首句一致、每个平台只有一条记录、TXT 与最终文本逐字一致、标签只加一次；检查图片实际路径与单帖 4 张边界。加权计算须覆盖最终发送文本，超长则保留事实重写或按取舍顺序删减，不暴力截断，也不拆成多帖。长帖、Articles、视频、GIF 和引用已有帖子不在本契约覆盖范围。

核对账号目标、部署版本、reply 范围、声明、媒体和时区，缺口具体写入 blocking_reasons。没有真实稿件和账号的情况下，只能宣称结构校验完成，不能宣称端到端或发布已验证。
