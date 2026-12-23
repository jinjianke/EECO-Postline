# AGENTS.md

> 当前界面调整：已移除独立学生查询页及其 /api/homeworks 接口。首页 / 自动跳转到编号最小的班级，班级页面统一用于查看、发布、编辑和删除作业。/class/<class_id> 和 /api/classes/<class_id>/homeworks 系列接口保留。下方涉及独立学生页的内容为历史记录。

本文件记录 EECO-Postline 项目的协作规则和必要背景。代理在本项目工作前应先阅读本文件，并以用户最新要求、实际代码和运行状态为准。

## 协作规则（最高优先级）

1. **默认只读；文档类 Markdown 例外。** 未经用户明确同意，不得修改、创建、删除、移动、重命名程序源码和运行相关文件（如 `.py`、`.html`、`.css`、`.js`、`.sql`、数据库文件、依赖和配置文件等）；不得结束、重启或启动服务进程；不得执行会改变项目状态的命令。**文档类 Markdown（如 `AGENTS.md`、`PROJECT_LOG.md`、README、说明和记录文档）可以直接创建或更新，无需逐次确认**，但必须保持事实准确。用户明确说“可以改”“帮我写入”“创建某个文件”等时，才可在该指令范围内操作程序文件。
2. **程序代码由用户手动落地。** 需要改程序代码时，默认只在对话中提供：文件路径与行号、修改目的、最小代码片段或完整代码、验证方法；由用户自己粘贴保存并反馈结果。不要替用户直接改程序文件。
3. **每次只推进一个可验证的小功能。** 先说明改哪里、为什么改、怎样验证，等用户确认结果后再进入下一步。
4. **优先让用户尝试。** 用户尝试前不直接给出完整答案；卡住时给提示、伪代码或局部示例。用户明确要求“你帮我写”时可以给可直接使用的代码，但程序代码仍默认由用户手动落地。
5. **代码审查要具体。** 指出错误、原因和最小修正；结合当前项目解释必要的 Flask、JavaScript、API、SQL 知识，避免连续的脱离项目的问答。
6. **以实际文件和运行状态为准。** 判断问题前先只读检查目录、代码和运行状态，不凭记忆下结论；不要用硬编码绝对路径、随意移动文件等方式绕过问题。
7. **学习范围。** 用户暂时不想系统学习 Linux，先在 Windows 本地完成并推进项目。

## 本地环境

- 系统：Windows PowerShell。
- 项目目录：`D:\Project\EECO-Postline\homework-board`。
- 虚拟环境：`.venv\Scripts\python.exe`（Python 3.14.6），Flask 3.1.3。
- 不要使用系统 `python`：它指向 TRAE 自带的精简 Python，缺少 venv 模块。
- 启动命令：`.\.venv\Scripts\python.exe -m flask --app app run`
- 访问地址：`http://127.0.0.1:5000/`
- 当前启动方式未开启自动重载；修改 Python 或模板后需要停止并重启服务。

## 技术栈

- Python + Flask
- SQLite（已接入；2026-12-19 起改为按班级模型）
- 原生 HTML/CSS/JavaScript
- JSON API

## 项目说明（2026-12-19 起改为按班级发布）

- 名称：EECO-Postline，作业布置公示系统。
- 按班级发布：每个班级有独立页面 `/class/<class_id>`，只管理本班作业。
- 学生按班级和日期查看作业。
- 不做学生提交作业。
- 一份作业只属于一个班级，不再支持一份作业发布到多个班。
- 移除老师概念：没有 `teachers` 表、`teacher_id`、老师页面和老师接口。
- 学生第一版不需要登录；班级页面目前也不做登录，拿到链接即可操作。以后如果加权限，按班级身份处理。
- 作业字段：`id`、`class_id`、`content`、`subject`、`homework_date`、`note`。
- 其中 `homework_date` 是作业所属日期，不是截止日期。
- 数据库表：`classes`、`homeworks`；`homeworks.class_id` 指向 `classes.id`。
- 暂不加入：文件上传、图片、微信小程序、通知推送、学生提交、完成打卡。

## 当前接口（以实际代码为准）

- `GET /`：学生页面；班级下拉框由 `classes` 表渲染。
- `GET /class/<class_id>`：班级发布与管理页面；班级不存在返回 404。
- `GET /api/homeworks?class_id=1&date=2026-12-18`：学生按班级和日期查询作业。
  - 缺少或无效的 `class_id`、缺少或空的 `date` 时返回 `{"error": "请提供班级编号和日期"}`，HTTP 状态码 400。
  - 成功返回 `{"items": [...]}`。
- `GET /api/classes/<class_id>/homeworks`：某个班级的全部作业；班级不存在返回 404。
- `POST /api/classes/<class_id>/homeworks`：向该班发布作业；JSON 字段为 `content`、`subject`、`homework_date`、`note`，成功返回 201 和 `{"id": ...}`。
- `PUT /api/classes/<class_id>/homeworks/<homework_id>`：修改该班作业的内容、学科、日期和备注；不能通过请求体更改所属班级；成功返回 200 和 `{"id": ...}`。
- `DELETE /api/classes/<class_id>/homeworks/<homework_id>`：删除该班的作业；成功返回 204；作业不存在或不属于该班返回 404。
- 旧的老师接口和 `/teacher` 页面已移除。

## 推进顺序

1. 班级数据模型、学生查看、班级发布/列表/修改/删除（已完成）。
2. 按需要加入班级登录与后端校验。
3. 完善页面样式、手机适配。
4. 最后考虑部署。


## 便携版与默认数据库

- 当前支持 start.bat 启动（本地使用 .venv，运行包使用 EXE），自动调用默认浏览器；服务使用 Waitress，仅监听本机。
- 打包执行 build.bat，详情见 DEPLOYMENT.md。Windows x64 包位于 release，默认数据库在 EXE 同目录。
- init_db.py 可重复导入，默认作业定义在 default_homeworks.py，当前有 27 份用户提供的作业，按 2026 年、班级 1 记录。日常启动不会重导入。
- 本地导入前已备份到 backups，未删除原有作业。
