# AGENTS.md

> 最后整理于 2026-12-25，当前正式版本 20261225。
> 本文件是当前协作背景，代码、用户最新指令和实际运行状态优先。历史开发过程见 PROJECT_LOG.md。

## 协作规则（最高优先级）

1. **默认只读；文档类 Markdown 例外。** 未经用户明确同意，不得修改、创建、删除、移动、重命名程序源码和运行相关文件（如 `.py`、`.html`、`.css`、`.js`、`.sql`、数据库文件、依赖和配置文件等）；不得结束、重启或启动服务进程；不得执行会改变项目状态的命令。**文档类 Markdown（如 `AGENTS.md`、`PROJECT_LOG.md`、README、说明和记录文档）可以直接创建或更新，无需逐次确认**，但必须保持事实准确。用户明确说“可以改”“帮我写入”“创建某个文件”等时，才可在该指令范围内操作程序文件。
2. **程序代码由用户手动落地。** 需要改程序代码时，默认只在对话中提供：文件路径与行号、修改目的、最小代码片段或完整代码、验证方法；由用户自己粘贴保存并反馈结果。不要替用户直接改程序文件。
3. **每次只推进一个可验证的小功能。** 先说明改哪里、为什么改、怎样验证，等用户确认结果后再进入下一步。
4. **优先让用户尝试。** 用户尝试前不直接给出完整答案；卡住时给提示、伪代码或局部示例。用户明确要求“你帮我写”时可以给可直接使用的代码，但程序代码仍默认由用户手动落地。
5. **代码审查要具体。** 指出错误、原因和最小修正；结合当前项目解释必要的 Flask、JavaScript、API、SQL 知识，避免连续的脱离项目的问答。
6. **以实际文件和运行状态为准。** 判断问题前先只读检查目录、代码和运行状态，不凭记忆下结论；不要用硬编码绝对路径、随意移动文件等方式绕过问题。
7. **学习范围。** 用户暂时不想系统学习 Linux，先在 Windows 本地完成并推进项目。

## 当前项目范围

EECO-Postline 用于班级多媒体电脑，包含班级作业公示和 EecoBot 独立聊天页。

- 班级页面统一查看、发布、编辑和删除作业，没有独立学生查询页。
- 首页自动跳转到数据库中编号最小的班级，目前默认入口为 /class/1。
- 每份作业只属于一个班级。没有老师模型、学生提交、完成打卡、通知或微信小程序。
- 作业模块目前没有账号和权限系统。服务默认仅监听本机 127.0.0.1。
- EecoBot 位于 /eecobot，主页面暂不添加入口，用户在班级多媒体电脑上使用。
- 两个页面版权均为 copyright by eecojjk，链接 https://eecojjk.cn。

## 本地环境与运行

- 系统为 Windows PowerShell，项目目录 D:\Project\EECO-Postline\homework-board。
- 虚拟环境 .venv\Scripts\python.exe，Python 3.14.6、Flask 3.1.3、Waitress 3.0.2。
- 使用项目虚拟环境，系统 python 可能指向其他软件附带的环境。
- 推荐双击 start.bat，服务就绪后自动调用默认浏览器。
- 命令行启动可使用以下方式。

    .\.venv\Scripts\python.exe -X utf8 launcher.py
    .\.venv\Scripts\python.exe -X utf8 launcher.py --no-browser

- 默认地址 http://127.0.0.1:5000/ 。关闭启动窗口或按 Ctrl+C 停止服务。
- launcher.py 检查端口、识别同目录同版本的已运行服务，支持 --port 和 --data-dir。
- 未开启自动重载。修改 Python 或已缓存的模板后，需要重启并刷新页面。
- Flask 自带 run 命令仅作为开发替代入口，没有 BAT 的浏览器启动和首次初始化流程。
- /_postline_health 仅由 launcher.py 注册，返回应用标识、数据目录与版本，Flask 测试客户端直接导入 app 时没有该路由。

## 作业页当前行为

- 选择日期查看作业，默认本机今天，前端从班级全部作业中筛选。
- 九科顺序为语文、数学、英语、物理、化学、生物、政治、历史、地理。
- 同一天同一学科只显示一张卡片，同科的多份记录在卡片内分段。
- 没有作业的学科不展示，空日期显示提示。桌面三列、平板两列、手机单列。
- 正文 20px，弱化日期和操作按钮。界面不显示数据库记录编号。
- 导航提供添加作业、全屏/退出全屏、当前日期 TXT 导出，无作业时禁用导出。
- TXT 含班级、日期、各科内容和备注，使用 UTF-8 BOM 与 Windows 换行。
- 发布与编辑复用原生 dialog。内容按条目填写，支持回车、新增、删除后重新编号和多行粘贴。
- 学科与日期使用自定义选择弹层。新增默认今天，编辑保留原日期。
- 卡片内保留各份记录的编辑与删除。成功后刷新列表，不显示常驻成功提示。
- 顶部大图标、班级发布标题和未登录红色提示均已移除。

## 数据模型与接口

SQLite 表为 classes(id, name) 与 homeworks(id, class_id, content, subject, homework_date, note)。
homeworks.class_id 外键指向 classes.id，删除班级时级联删除。
homework_date 是作业所属日期，content 是编号条目组成的文本，当前没有独立条目表。

| 方法与路径 | 行为 |
| --- | --- |
| GET / | 跳转到编号最小的班级，无班级返回 404 |
| GET /class/<class_id> | 班级页面，班级不存在返回 404 |
| GET /eecobot | 独立 EecoBot 预览 |
| GET /api/classes/<class_id>/homeworks | 班级全部作业，返回 items，班级不存在返回 404 |
| POST /api/classes/<class_id>/homeworks | 发布，成功返回 201 和 id |
| PUT /api/classes/<class_id>/homeworks/<homework_id> | 修改本班作业，成功返回 200 和 id |
| DELETE /api/classes/<class_id>/homeworks/<homework_id> | 删除本班作业，成功返回 204，记录不存在或不属于本班返回 404 |

发布与修改字段为 content、subject、homework_date、note。前三项校验为非空字符串，note 默认空字符串，非法请求返回 400。日期格式及九科学科白名单尚未在后端严格校验。
旧 /teacher、老师接口及 /api/homeworks 已移除，templates/index.html 不再存在。

## 默认数据、升级与备份

- 源码默认数据在项目根目录 homework.db，冻结 EXE 默认数据在 EXE 同目录 homework.db。
- init_db.py 可建表并重复导入，通过完整字段匹配跳过相同作业，不是数据库结构迁移工具。
- default_homeworks.py 含 27 份用户提供的作业，8 个日期，按 2026 年、班级 1 保存。
- 两份 11.30 均保留，12.8 的通用备注 rxrx4xzz33xr 附在当天语文作业中。
- launcher 仅在数据库缺失时初始化，正常启动不会补回已删除的默认作业。
- 本地数据库包含用户修改，不能当成固定测试数据。历史导入保留了原有 7 份并新增 27 份，此数量只是当时记录。
- 升级先停止服务并备份，再将旧 homework.db 复制到新版目录替换默认库。如调整结构，需单独实现迁移。
- 正式包初始化干净默认库，不复制本地运行库、备份或浏览器聊天记录。

## EecoBot 当前状态与边界

- 前端支持新建、切换、删除会话，图片上传/粘贴/预览，演示流式输出、停止、重新回答和复制。
- 当前开发代码已接入 DeepSeek 官方后端代理、SSE 和图文请求；用户已填写真实 Key，已完成 DeepSeek Flash 文字与图片基础联调。已发布 20261225 包仍为演示版。
- GET /api/eecobot/config 返回无密钥状态信息，POST /api/eecobot/chat 验证并转发多轮对话。
- deepseek_api.py 从数据目录 deepseek.local.json 或 DEEPSEEK_API_KEY/DEEPSEEK_MODEL 环境变量读取配置，不自动读 .env；Key 文件被 Git 忽略。
- 官方图文默认模型 deepseek-flash，deepseek-v4-pro 当前按文字模式接入，含图时提示切换 Flash。当前关闭 thinking，仅返回正式回答。
- 前端演示传输层已替换为真实 fetch，旧演示答案保留显示但不进入模型上下文。停止取消本地请求，上游关闭可能延迟。
- 会话和图片在当前浏览器 IndexedDB 中，数据库名 eecobot，不在 homework.db。
- 更换浏览器、主机名或端口不共享聊天记录，清理网站数据会删除记录。
- Markdown-it 14.1.0、DOMPurify 3.2.7、KaTeX 0.16.22 与 mhchem 本地分发，许可证位于 static/vendor。
- 支持常见 Markdown、表格、代码块、数学物理公式与化学式。HTML 输入关闭，渲染结果清理，公式 trust 关闭。
- 当前没有 Mermaid、专用任务复选框/脚注插件或代码语法高亮，KaTeX 不等于完整 LaTeX。
- EecoBotTransport.reply 已连接后端流式回答，接收完整对话、model 和 AbortSignal，逐段返回文本。失败、停止及旧演示答案不传为正式上下文。
- 已确认先接 DeepSeek 官方 API，以后可能接中转站的 GPT/Claude。当前可切换 Flash/Pro；中转站、GPT/Claude 尚未实现。
- 系统提示词由用户后续提供。读取本地文件、引用当天作业和其他 Agent 工具能力以后再做。
- API Key 由后端本地配置读取，不放入前端代码、Git 或发布包。本机 Key 已由用户填写，真实值不得写入记录或输出。

## 主要文件

- app.py 提供页面与班级接口，version.py 保存正式版本。
- templates/class.html、static/style.css、static/form-controls.js 负责作业界面。
- templates/eecobot.html、static/eecobot.css、static/eecobot.js 负责聊天预览。
- launcher.py、start.bat 负责运行，build_package.py、build.bat 负责打包。
- init_db.py、default_homeworks.py 负责初始化与预置作业。
- README.md 为项目入口，DEPLOYMENT.md 为运行和升级说明，EECOBOT.md 为聊天预览说明，RELEASE_NOTES.md 为首版说明。

## GitHub 与发布

- 公开仓库 https://github.com/jinjianke/EECO-Postline ，origin 已配置，开发分支 main。
- 首版标签 20261225，发布提交 b4a7ac1。
- Release https://github.com/jinjianke/EECO-Postline/releases/tag/20261225 。
- 附件为 EECO-Postline-20261225-windows-x64.zip 和同名 .zip.sha256。
- 正式构建命令为 .\.venv\Scripts\python.exe -X utf8 build_package.py --release。
- build.bat 生成包含版本和时间戳的开发包。正式输出已存在时构建停止，避免覆盖。
- 打包使用 PyInstaller 6.22.3，包含 Python、模板、静态资源及干净默认数据库。
- 已在 Windows 11 x64 验证，面向 Windows 10/11 x64，其他目标电脑尚未实测。
- .venv、__pycache__、运行库、.env、build、release、backups 不提交 Git。
- 发布标签和已上传附件不随后续普通文件修改自动更新。文档更新也需另行提交/推送才会同步远程。

## 后续工作

1. DeepSeek Flash 文字和图片基础联调已通过，下一步按实际学科题目验收复杂问题和手写图片表现。
2. 接入后验证多轮上下文、图片、停止请求、错误反馈和学科公式。
3. 决定是否将聊天记录迁移到后端 SQLite，提供保存和迁移方案。
4. 用户提供系统提示词后接入。文件、作业引用和 Agent 工具能力保持后续范围。联网状态与后续工具事件规范见 AGENT_STATES.md。
5. 作业权限、严格校验和数据库迁移按后续需求推进，不视为当前已完成能力。

## 联网与 Agent 运行状态（开发代码）

- Flash 已接官方联网工具，开关默认关闭，Pro 禁用。按实际工具事件显示搜索/网页读取，未执行则不显示。
- agent_events.py 为统一状态注册表，web_events.py 适配分片工具事件及来源，前端展示当前状态和可展开过程，保存在 IndexedDB。
- server_tool_calls 的签名上下文用于链接多轮追问，推理正文不显示或持久化。公开来源只允许 http/https。
- 文件打开/读取、文档解析、读取作业、执行工具和等待确认是禁用预留状态，当前不得展示为已执行。扩展方法见 AGENT_STATES.md。
- 17 项后端测试、官方真实搜索/读取和浏览器状态/来源/历史恢复均已验证，失败与停止使用模拟事件验证。未更新发布包。
