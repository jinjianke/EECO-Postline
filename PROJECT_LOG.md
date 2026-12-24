# EECO-Postline 项目记录

> 当前界面调整：已移除独立学生查询页及其 /api/homeworks 接口。首页 / 自动跳转到编号最小的班级，班级页面统一用于查看、发布、编辑和删除作业。/class/<class_id> 和 /api/classes/<class_id>/homeworks 系列接口保留。下方涉及独立学生页的内容为历史记录。

> 最后更新：2026-12-20
> 维护约定：本文件属于文档类 Markdown，可直接维护；内容以用户确认的事实和实际验证结果为准，具体代码以实际文件为准。

## 1. 项目概况

- 名称：EECO-Postline，作业布置公示系统。
- 按班级发布：每个班级有独立页面 `/class/<class_id>`，只管理本班作业。
- 学生按班级和日期查看作业。
- 不做学生提交作业。
- 一份作业只属于一个班级，不再支持一份作业发布到多个班。
- 老师概念已移除：没有 `teachers` 表、`teacher_id`、老师页面和老师接口。
- 学生第一版不需要登录；班级页面目前也不做登录，拿到链接即可操作。以后如加权限，按班级身份处理。
- 暂不加入：文件上传、图片、微信小程序、通知推送、学生提交、完成打卡。

## 2. 技术栈与本地环境

- 后端：Python + Flask
- 数据库：SQLite（已按班级模型重建）
- 前端：原生 HTML/CSS/JavaScript
- 接口：JSON API
- 系统：Windows PowerShell
- 项目目录：`D:\Project\EECO-Postline\homework-board`
- 虚拟环境：`.venv\Scripts\python.exe`，Python 3.14.6
- Flask：3.1.3
- 版本控制：Git（本地仓库，分支 `main`；`.venv/`、`__pycache__/`、`homework.db` 不提交）
- 启动命令：

```powershell
.\.venv\Scripts\python.exe -m flask --app app run
```

- 访问地址：`http://127.0.0.1:5000/`
- 当前启动方式未开启自动重载；修改 Python 或模板后需要停止并重启服务。

## 3. 当前目录结构

```text
homework-board/
├── app.py                  # Flask 应用：学生查询、班级页面和按班级接口
├── init_db.py              # SQLite 初始化脚本（建表、测试数据）
├── homework.db             # SQLite 数据库（classes、homeworks 两张表）
├── templates/
│   ├── index.html          # 学生查看页面（含 JavaScript）
│   └── class.html          # 班级发布与管理页面（表单和 JavaScript）
├── static/
│   └── style.css           # 页面样式（含基础手机适配）
├── AGENTS.md               # 项目协作规则
├── PROJECT_LOG.md          # 本文件，项目记录
├── .gitignore              # Git 忽略规则
└── .venv/                  # 项目虚拟环境
```

说明：旧的 `templates/teacher.html` 和根目录旧 `index.html` 已删除；页面模板统一放在 `templates/`。

## 4. 数据模型与接口

### 4.1 数据库表

```text
classes
- id INTEGER PRIMARY KEY
- name TEXT NOT NULL

homeworks
- id INTEGER PRIMARY KEY
- class_id INTEGER NOT NULL，外键指向 classes.id，删除班级时级联删除
- content TEXT NOT NULL
- subject TEXT NOT NULL
- homework_date TEXT NOT NULL
- note TEXT NOT NULL DEFAULT ''
```

- 不再有 `teachers` 表、`homework_classes` 表、`teacher_id` 字段。
- `homework_date` 是作业所属日期，不是截止日期。
- 当前种子数据：
  - 班级 1、班级 2；
  - 班级 1 有一条 2026-12-18 的数学作业；
  - 班级 2 有一条 2026-12-18 的英语作业。

### 4.2 页面

- `GET /`：学生页面；班级下拉框由 `classes` 表渲染。
- `GET /class/<class_id>`：班级发布与管理页面；班级不存在返回 404。
- 当前可用的班级页面链接：`/class/1`、`/class/2`。
- `/teacher` 页面已移除。

### 4.3 JSON API

`GET /api/homeworks?class_id=1&date=2026-12-18`

- 按班级和日期查询作业。
- 成功返回 `{"items": [...]}`；每条作业包含 `id`、`class_id`、`content`、`subject`、`homework_date`、`note`。
- 缺少或无效的 `class_id`、缺少或空的 `date` 返回 400。
- 日期格式尚未严格校验。

`GET /api/classes/<class_id>/homeworks`

- 返回该班全部作业；按 `id` 排序。
- 班级不存在返回 404，JSON 错误。

`POST /api/classes/<class_id>/homeworks`

请求体：

```json
{
  "content": "背诵古诗两首",
  "subject": "语文",
  "homework_date": "2026-12-20",
  "note": "家长签字"
}
```

- 班级编号由 URL 决定，不在请求体中传 `class_id`。
- `content`、`subject`、`homework_date` 必填；`note` 可省略，默认空字符串。
- 成功返回 201 和 `{"id": 新作业编号}`。
- JSON 或字段不合法返回 400；班级不存在返回 404。

`PUT /api/classes/<class_id>/homeworks/<homework_id>`

- 修改该班级中的一份作业。
- 请求体字段与发布相同：`content`、`subject`、`homework_date`、`note`。
- 不能通过请求体修改作业所属的班级；班级由 URL 决定。
- 成功返回 200 和 `{"id": 作业编号}`。
- JSON 或字段不合法返回 400；班级不存在、作业不存在或不属于该班返回 404。

`DELETE /api/classes/<class_id>/homeworks/<homework_id>`

- 只允许删除属于该班级的作业。
- 成功返回 204。
- 作业不存在或不属于该班返回 404。
- 旧的 `DELETE /api/homeworks/<id>?teacher_id=...` 已移除。

## 5. 当前实现

### 5.1 后端

- [app.py](app.py) 创建 Flask 应用，数据库路径通过 `app.root_path` 定位项目根目录下的 `homework.db`。
- `connect_db()` 统一建立连接、设置 `row_factory` 并开启 `PRAGMA foreign_keys = ON`。
- `parse_homework_payload()` 集中校验作业字段，供发布和修改接口共用。
- 实现学生查询、班级页面、班级作业列表、按班级发布、按班级修改和按班级删除。
- 所有查询使用 `?` 占位符，连接在 `finally` 中关闭。
- 原老师页面、老师列表接口和老师删除接口已全部移除。

### 5.2 SQLite

- [init_db.py](init_db.py) 创建 `classes`、`homeworks` 两张表，写入 2 个班级和 2 条测试作业，并查询验证外键。
- [homework.db](homework.db) 已清空并按新结构重建；`homeworks.class_id` 外键删除行为是 `ON DELETE CASCADE`。
- 当前初始化脚本只能首次运行；重复运行会因表已存在而报错，需要先删除 `homework.db`。

### 5.3 学生页面

[templates/index.html](templates/index.html)：

- 班级选项来自 `classes` 表，不再写死；
- 选择班级和日期后调用 `GET /api/homeworks`；
- 渲染学科、内容和可选备注；
- 处理加载中、无结果、缺少参数和请求失败提示；
- 使用 `textContent` 和 DOM API，避免把作业内容当作 HTML 执行。

### 5.4 班级页面

[templates/class.html](templates/class.html)：

- 页面地址中的班级编号决定当前班级，标题显示班级名称；
- 发布表单只包含作业内容、学科、日期、备注，不再有老师或班级选择器；
- 发布调用 `POST /api/classes/<class_id>/homeworks`；
- 页面加载时调用 `GET /api/classes/<class_id>/homeworks` 显示本班作业；
- 每条作业有“编辑”和“删除”按钮；
- 点击“编辑”会把内容、学科、日期和备注填回发布表单，按钮变为“保存修改”，并出现“取消编辑”；
- 保存修改时调用 `PUT /api/classes/<class_id>/homeworks/<id>`；只提交内容、学科、日期、备注，作业仍属于当前班级；
- 删除前会弹确认框，确认后调用 `DELETE /api/classes/<class_id>/homeworks/<id>`；
- 发布、修改或删除成功后自动刷新列表；修改成功或取消编辑后表单恢复为发布模式；
- 目前没有登录保护，拿到班级链接即可操作；
- 样式由 `static/style.css` 提供，包含桌面布局和基础手机适配。

## 6. 方向调整与验证记录

2026-12-19，用户决定改变项目方向：

- 移除老师发布模型和多班级共享；
- 每个班级使用独立页面链接，自己发布自己的作业；
- 一份作业只属于一个班级；
- 清空旧数据库并按新模型重建。

此前基于老师、`teachers`、`teacher_id`、`homework_classes` 的实现和测试记录已废弃，相关代码、表和模板已移除；保留的历史学习内容（Flask 模板、JavaScript fetch、SQLite 基础、外键和关系设计）仍是本项目的基础。

### 本次重构验证

使用 Flask 测试客户端和临时数据库验证，测试没有写入正式数据库：

- `/`、`/class/1`、`/class/2` 返回 200；`/class/999` 返回 404；旧 `/teacher` 返回 404；
- 首页班级选项来自数据库，班级页面显示正确班级名称；
- 学生查询：班级 1 只返回数学作业，班级 2 只返回英语作业，缺少参数返回 400；
- 班级列表接口：班级 1、2 正常返回，班级 999 返回 404；旧老师列表接口返回 404；
- 发布：返回 201 和新 id，只出现在目标班级，学生查询可见；
- 发布非法 JSON、缺少字段、错误字段类型返回 400；向不存在的班级发布返回 404；
- 删除：错误班级删除返回 404 且原作业仍在；正确班级删除返回 204；重复删除返回 404；
- 临时数据库最终只有 `classes`、`homeworks` 两张表，种子数据正确。

### 2026-12-19 — 页面样式（AirPortal 风格）

- 改动文件：新增 `static/style.css`；`templates/index.html`、`templates/class.html` 的 `<head>` 增加 viewport 和样式链接。
- 修改目的：仿照 AirPortal 的简洁居中单栏风格，给两个页面统一浅灰底、白色圆角卡片、蓝色主按钮、圆角输入框、作业卡片和手机适配。
- 说明：airportal.cn 在当前环境返回 403，样式按该站点公开的视觉特征近似实现，品牌色等变量集中在 CSS 的 `:root`。
- 验证方法：使用 Flask 测试客户端请求 `/`、`/class/1`、`/class/2`、`/class/999` 和 `/static/style.css`，检查状态码和样式链接。
- 验证结果：`/`、`/class/1`、`/class/2` 返回 200，`/class/999` 返回 404，`/static/style.css` 返回 200（`text/css`），两个页面均包含样式链接。
- 遗留问题：运行中的旧服务（23:33 启动）尚未重启，仍加载旧代码和旧模板，需要在浏览器确认前重启；浏览器视觉效果和手机布局待用户确认。
- 后续调整：用户提供 AirPortal 首页截图后，按截图重做样式——白色圆角浮动导航条、纯 CSS 云朵方块标志、浅蓝色大标题、蓝色发光主按钮、白色次级按钮、底部版权行；两个模板增加 `header.topbar`、`main.page`、`footer.footer` 结构并保留原有 id 和 JavaScript。测试客户端验证 `/`、`/class/1` 返回 200 且包含新结构。

### 2026-12-20 — 班级内修改作业

- 改动文件：`app.py` 新增 `PUT /api/classes/<class_id>/homeworks/<homework_id>`；`templates/class.html` 增加编辑、保存修改、取消编辑；`static/style.css` 增加编辑按钮和取消按钮样式。
- 修改目的：在班级页面复用发布表单完成本班作业修改，不允许通过请求修改作业所属班级。
- 验证方法：Flask 测试客户端配合临时数据库；Node.js 检查渲染后的页面脚本语法。
- 验证结果：合法 PUT 返回 200，内容、学科、日期、备注更新；学生查询新日期可见、旧日期为空，班级 2 不受影响；缺少字段或非法 JSON 返回 400；班级不存在、作业不存在或属于其他班级返回 404 且数据不变；发布、删除功能回归通过；页面包含编辑、保存修改、取消编辑代码；`/static/style.css` 返回 200；Node.js 语法检查通过。
- 遗留问题：日期格式仍只检查非空；发布、修改、删除仍没有登录保护。

## 7. 关键决定

- 每个班级有独立页面链接，例如 `/class/1`。
- 一份作业只属于一个班级。
- 老师概念不再参与数据模型、页面和接口。
- 发布、修改和删除接口使用班级编号作为 URL 的一部分；当前没有登录，后续如加权限需校验当前班级身份。
- 清空并重建测试数据库；当前数据库只包含新模型的种子数据。
- 不在第一版加入文件上传、图片、通知、学生提交和完成打卡。
- 文档类 Markdown（如 `AGENTS.md`、`PROJECT_LOG.md`）可直接维护；程序源码和运行相关文件仍需用户明确授权。
- 使用 Git 进行本地版本管理；`.venv/`、`__pycache__/`、`homework.db` 不提交，数据库由 `init_db.py` 重建。
- 暂不系统学习 Linux，先在 Windows 本地完成项目。

## 8. 已知问题与待改进

- 当前 `init_db.py` 不能重复运行，重复执行会因表已存在而报错。
- 日期只检查是否为空，尚未验证 `YYYY-MM-DD` 格式和日期有效性。
- 数据库缺失或表结构不正确时，接口目前会返回 500 错误，尚未专门处理。
- 目前没有任何登录保护，班级页面和接口仅凭班级编号操作；后续如需要权限，应加入班级登录并在后端校验。
- 还没有统一的班级管理入口，目前需要直接访问 `/class/1`、`/class/2` 这类链接。
- 已加入 AirPortal 风格样式和基础手机适配（待浏览器确认）；还未实现记住所选班级。
- 当前前端仍把非 JSON 响应或解析失败归入“网络异常”，错误提示可以区分得更准确。

## 9. 下一步

- [x] 按班级模型重建数据表和数据库。
- [x] 学生按班级和日期查询。
- [x] 班级独立页面、发布、列表和删除。
- [x] 实现班级内修改作业。
- [ ] 视需要加入班级登录与后端权限检查。
- [ ] 完善页面样式和手机布局。
- [ ] 最后考虑部署。
- [ ] （可选）创建远程仓库并推送。

## 10. 追加记录模板

```markdown
### YYYY-MM-DD — 功能名称

- 改动文件：
- 修改目的：
- 验证方法：
- 验证结果：
- 遗留问题：
```


### 按学科卡片和日期展示

- 班级页面默认查看本机今天的作业，可用顶部日历切换日期。
- 已布置学科按九科顺序展示，同一日期同一学科只有一张卡片，卡片内保留每份作业的编辑与删除。
- 桌面三列，平板两列，手机单列，未布置学科不展示。
- 界面移除数据库编号字样，数据库结构不变。
- 临时数据验证同科合并、隐藏空学科、日期切换、空日期提示及编辑删除目标正确，未写入正式数据。


### Windows 便携运行包与默认作业导入

- 新增 launcher.py、start.bat、build.bat、build_package.py、requirements-build.txt 和 DEPLOYMENT.md。
- 运行包自带 Python，使用 Waitress 监听 127.0.0.1:5000，服务就绪后调用系统默认浏览器。重复启动同目录只打开页面，其他程序占用端口时提示错误。
- 默认数据库放在 EXE 旁边，正常启动不重复导入，数据库缺失时才初始化。
- default_homeworks.py 保存用户提供的 27 份作业，8 个日期，统一按 2026 年、班级 1 录入。两份 11.30 都保留，12.8 通用备注附在语文作业中。
- 本地 homework.db 原有 7 份作业保留，追加 27 份后共 34 份。导入前备份位于 backups/homework-before-import-20261224-005018.db。
- ZIP 使用干净的默认数据库，含 27 份作业，不携带本地试用记录。
- Windows 11 x64 实际解压 EXE 测试通过，覆盖中文空格目录、静态资源、重复启动、端口冲突、增删改、重启持久化及缺失数据库首次初始化。实际执行 BAT 验证服务启动和默认浏览器调用，本地服务已切换到源代码 launcher 并使用项目数据库。
- 最终 ZIP 为 release/EECO-Postline-20261224-005239.zip，约 15 MB。其他目标电脑环境尚未实测。


### 20261225 首版发布准备

- 整理 README、版本记录和 Windows 部署说明，版本统一为 20261225。
- 两个页面的版权文字统一为 copyright by eecojjk，链接 https://eecojjk.cn。
- 正式包包含作业全屏、TXT 导出、EecoBot 前端预览及本地渲染资源。
- 正式包以干净默认数据库分发，不携带本地修改或备份。
- 已解压验证 EXE 运行、版本、版权、27 份默认作业及资源，并生成 SHA-256 校验文件。
- GitHub 公开仓库目标为 jinjianke/EECO-Postline，发布标签 20261225。
