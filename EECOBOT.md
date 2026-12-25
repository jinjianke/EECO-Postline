# EecoBot · DeepSeek 官方 API 接入

独立访问 /eecobot，班级作业主页没有增加入口。

## 本地配置

打开程序目录的 deepseek.local.json，在 api_key 中填写 DeepSeek 官方 Key。该文件已加入 Git 忽略，不能上传到仓库。源码运行时目录为项目根目录，运行包中为 EXE 所在目录；使用 --data-dir 时跟随数据目录。

本机已由用户填写 API Key，并通过文字与图片真实调用测试。其他电脑可将 deepseek.example.json 复制为 deepseek.local.json 后填写。

    {
      "api_key": "填写你的官方APIKey",
      "model": "deepseek-flash",
      "max_tokens": 4096,
      "system_prompt": ""
    }

model 可选 deepseek-flash 或 deepseek-v4-pro，默认 Flash。Flash 按官方图文接口发送图片，Pro 当前按文字模式接入，含图片的对话会提示切换 Flash。下拉菜单按会话保存选择。

max_tokens 为单次输出上限，当前允许 1 到 16384，默认 4096。system_prompt 为可选项，用户尚未提供正式提示词，默认留空。当前请求显式关闭 thinking，仅转发正式回答，不传出 reasoning_content。

也可用环境变量 DEEPSEEK_API_KEY、DEEPSEEK_MODEL 覆盖文件配置，不会自动读取 .env。配置每次请求重新加载，填好 Key 后刷新页面即可，无需为更换 Key 重启服务。

页面启动时自动读取配置，不显示导航栏配置状态按钮。配置错误、Key 无效、余额不足、限流、网络超时和中断会显示对应提示，不会回退到演示答案。

官方参考资料为 https://api-docs.deepseek.com/ 和 https://api-docs.deepseek.com/guides/vision/ 。

## 当前对话逻辑

- 新建、切换、删除会话，文字输入、图片上传/粘贴、预览和移除。
- 前端只向本地 Flask 发请求，由后端携带 Key 请求 https://api.deepseek.com/chat/completions。
- 多轮消息和用户图片按官方 Chat Completions 格式传递，回复采用 SSE 流式显示。
- 支持停止生成、重新回答和复制。停止会取消本地 fetch，后端流关闭时释放上游连接；上游如果正在阻塞读取，释放可能延迟到下一段数据或读取超时，不能承诺立即停止计费。
- 不自动重试失败的收费请求，由用户决定是否重新回答。
- 回复错误与回答正文分开保存，失败或停止的回答不用于下一次上下文。
- 旧演示会话仍能查看，演示回答带历史标识并从 API 上下文排除。可新建会话开始真实问答。

## 限制与数据

- 单次最多 80 条消息、累计文字 200000 字符、单条 20000 字符。
- 每条用户消息最多 4 张图片。前端接收 JPG/PNG/WebP 原文件最多 10 MB，缩放到最长边 1800 像素后保存为 JPEG。后端校验图片编码及文件头，单张编码前最多 6 MB，请求体最多 32 MB。
- 图片与消息会发送至 DeepSeek 官方服务，真实调用使用账户 API 额度。
- 聊天记录和图片仍在此浏览器的 IndexedDB，不在 homework.db；更换浏览器、主机名或端口不共享，清理网站数据会删除。
- 系统提示词待用户后续提供，本地文件读取、当天作业引用和 Agent 工具能力仍未接入。
- 实际班级复杂题目及手写图片的准确性，仍需结合使用情况验收。

## 渲染

Markdown-it 14.1.0、DOMPurify 3.2.7、KaTeX 0.16.22 与 mhchem 本地分发，许可证位于 static/vendor，不使用外部 CDN。

支持常用 Markdown、表格、代码块和数学物理化学公式，HTML 输入关闭，结果通过 DOMPurify 清理，KaTeX trust 关闭。

## 联网搜索与运行状态

输入框新增联网搜索开关，默认关闭并按会话保存，当前支持 Flash。开启后允许官方搜索和读取用户提供的网页链接，模型按需要执行，未调用时不显示虚构搜索状态。

回答上方显示当前状态，可展开运行过程，回答下方提供参考来源。步骤、来源和工具签名保存在浏览器会话中，刷新后可恢复并用于链接追问。

文件打开/读取、文档解析、当天作业和工具执行已有预留状态，但对应能力尚未接入。完整事件协议及扩展顺序见 AGENT_STATES.md。

## 文件与接口

- deepseek_api.py 负责本地配置、请求校验、官方请求、SSE 转发与错误映射。agent_events.py 定义统一状态，web_events.py 适配工具事件、来源与签名上下文。
- GET /api/eecobot/config 仅返回 ready、模型列表、默认模型与配置提示，不返回 Key。
- POST /api/eecobot/chat 接收 messages 和 model，接受可选布尔 web_search，流式返回 delta、agent_status、sources、context、done 或 error 事件。
- static/eecobot.js 的 EecoBotTransport.reply 负责 fetch、UTF-8 分片与 SSE 解析。
- deepseek.example.json 为无密钥模板，build_package.py 仅复制该模板，实际 deepseek.local.json 不会进入运行包。

## 验证与发布状态

本次已完成 11 项后端单元测试，并用本地模拟接口验证浏览器流式 UTF-8 分片、多轮上下文、图片、模型切换、错误重试、取消和刷新恢复。测试没有请求真实 DeepSeek，也没有消耗额度。

2026-12-25 已用用户配置的真实 Key 完成 DeepSeek Flash 官方基础联调。浏览器发起两次请求，文字题 3x+7=22 正确返回 x=5；自绘图片的 Q9K7、2 个红色三角形、3 个蓝色圆形及方程答案 x=7 均识别正确。已检查正文公式正常渲染，无前端脚本错误。测试素材与结果在 build/live-deepseek-test，未读取或输出密钥，也未修改作业数据库。GitHub 标签 20261225 及其已发布包仍是前端演示版，不会因当前源码修改自动更新。本次未推送 GitHub、更新版本号或重新发布运行包。
