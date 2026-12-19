# EECO-Postline 项目记录

> 最后更新：2026-12-19
> 维护约定：本文件属于文档类 Markdown，可直接维护；内容以用户确认的事实和实际验证结果为准，具体代码以实际文件为准。

## 1. 项目概况

- 名称：EECO-Postline，作业布置公示系统。
- 老师发布、公示作业；学生按班级和日期查看。
- 不做学生提交作业。
- 一份作业可以同时发布到多个班，接入数据库后通过多对多关联表实现。
- 学生第一版不需要登录；老师后续需要登录，且只能修改和删除自己发布的作业。
- 暂不加入：文件上传、图片、微信小程序、通知推送、学生提交、完成打卡。

## 2. 技术栈与本地环境

- 后端：Python + Flask
- 数据库：SQLite（已接入 `/api/homeworks` 的查询和发布接口）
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
├── app.py                  # Flask 应用、页面路由和 SQLite 查询/发布 API
├── init_db.py              # SQLite 初始化脚本（建库、建表、测试数据）
├── homework.db             # SQLite 数据库（当前已有 classes、teachers、homeworks、homework_classes 表）
├── templates/
│   ├── index.html          # 学生查看页面（含 JavaScript）
│   └── teacher.html        # 老师发布页面（表单和 JavaScript）
├── AGENTS.md               # 项目协作规则
├── PROJECT_LOG.md          # 本文件，项目记录
├── .gitignore              # Git 忽略规则
└── .venv/                  # 项目虚拟环境
```

说明：所有页面模板都位于 `templates` 目录，应用默认从该目录加载模板；根目录旧 `index.html` 已删除，避免与正式模板混淆。

## 4. 数据与接口

### 4.1 作业字段

| 字段 | 说明 |
|---|---|
| `id` | 唯一编号，未来作为主键 |
| `content` | 作业内容 |
| `subject` | 学科 |
| `homework_date` | 作业所属日期，不是截止日期 |
| `teacher_id` | 发布老师编号 |
| `note` | 可选备注 |

`/api/homeworks` 现在通过 `homeworks` 和 `homework_classes` 查询 SQLite，返回 `id`、`content`、`subject`、`homework_date`、`teacher_id`、`note` 六个字段，不再返回临时的 `class_ids`。SQLite 数据库 `homework.db` 已建立 `classes`、`teachers`、`homeworks`、`homework_classes` 四张表并插入测试数据；作业与班级的关系通过 `homework_classes` 保存。

计划数据库表：

- `teachers`：老师
- `classes`：班级
- `homeworks`：作业
- `homework_classes`：作业与班级的多对多关联

### 4.2 当前接口

`GET /api/homeworks?class_id=1&date=2026-12-18`

- 按班级和日期筛选作业。
- 成功返回 `{"items": [...]}`。
- 缺少或无效的 `class_id`、缺少或空的 `date` 时返回：
  `{"error": "请提供班级编号和日期"}`，HTTP 状态码 400。
- 尚未严格验证日期格式。

`POST /api/homeworks`

请求体示例：

```json
{
  "content": "背诵古诗两首",
  "subject": "语文",
  "homework_date": "2026-12-20",
  "teacher_id": 1,
  "note": "家长签字",
  "class_ids": [1, 2]
}
```

- 成功返回 HTTP 状态码 201 和 `{"id": 新作业编号}`。
- 必填 `content`、`subject`、`homework_date`；`note` 可省略，默认空字符串；`teacher_id` 必须为整数且指向已存在的老师；`class_ids` 必须是非空、无重复的整数数组，且每个班级都存在。
- 作业与班级关联在同一个事务中写入；字段校验失败或外键错误时返回 `400`，不会留下半条作业。
- `teacher_id` 目前暂时由请求传入；登录功能完成后改为从登录状态获取。
- `homework_date` 尚未严格验证日期格式。

当前测试数据：

- 班级 1、2026-12-18：返回数学作业 1 条。
- 班级 2、2026-12-18：返回数学和英语作业共 2 条。
- 班级 1 和班级 2、2026-12-19：都能查到通过老师页面新增的物理作业（id=3）。

## 5. 当前实现

### 5.1 后端

- [app.py](app.py) 创建 Flask 应用，数据库路径通过 `app.root_path` 定位项目根目录下的 `homework.db`。
- 实现 `GET /api/homeworks`：校验参数后，通过 SQLite 的 `homeworks` 与 `homework_classes` 关联表按 `class_id` 和 `date` 筛选；使用 `?` 占位符，并在 `finally` 中关闭连接。
- 实现 `POST /api/homeworks`：校验 JSON 和字段类型，在事务中写入一条 `homeworks` 和多条 `homework_classes`；通过外键约束验证老师和班级是否存在；成功返回 201 和新作业 id，失败返回 400 且回滚。
- `connect_db()` 为发布接口建立数据库连接并开启 `PRAGMA foreign_keys = ON`。
- 原内存作业列表已删除，接口数据只有一个来源：SQLite。
- `GET /` 调用 `render_template("index.html")` 渲染学生页面。
- 模板路径问题已修复：正确写法是 `render_template("index.html")`，参数相对 `templates` 目录，而不是 `render_template("templates/index.html")`。

### 5.2 SQLite（表与关联已建立）

- [init_db.py](init_db.py)：连接 `homework.db`，创建 `classes`、`teachers`、`homeworks`、`homework_classes` 四张表，插入班级、老师、两条作业和三组作业—班级关联，并查询验证外键与 JOIN。
- [homework.db](homework.db)：当前包含上述四张表和测试数据；`homeworks.teacher_id` 指向 `teachers.id`，`homework_classes` 用联合主键保存作业与班级的多对多关系，两条关联外键都设置为 `ON DELETE CASCADE`。
- 已通过只读查询确认：班级 1 在 2026-12-18 返回数学作业，班级 2 返回数学和英语作业，其他日期返回空；级联删除在事务中验证后已回滚。
- API 的查询和发布接口已接入数据库；老师修改、删除接口尚未实现。
- 当前初始化脚本只能首次运行；重复运行会因表已存在而报错。

### 5.3 学生页面

[templates/index.html](templates/index.html) 包含：

- 班级下拉框（班级 1、班级 2）。
- 日期输入框（默认 2026-12-18）。
- “查看作业”按钮。
- 作业列表容器 `#homework-list`。
- JavaScript 逻辑：
  - 点击按钮读取班级和日期。
  - 客户端检查必填值。
  - 拼接 `/api/homeworks?class_id=...&date=...` 并发起 `fetch` 请求。
  - 检查 `response.ok`，解析 JSON。
  - 渲染学科、内容和可选备注。
  - 处理“正在加载”“该日期没有作业”“请选择班级和日期”等提示。
  - 请求异常时显示“网络异常，请稍后重试。”并在控制台输出错误。
  - 使用 `createElement` 和 `textContent` 创建内容，避免把作业文本当作 HTML 执行。

### 5.4 老师发布页面

- 新增 `GET /teacher` 路由：通过 `connect_db()` 读取 `teachers` 和 `classes`，并渲染 `templates/teacher.html`。
- [templates/teacher.html](templates/teacher.html) 包含作业内容、学科、日期、备注、发布老师下拉框和班级多选框；老师和班级选项来自数据库，不在 HTML 中硬编码。
- 页面 JavaScript 校验输入，收集所选班级编号，调用 `POST /api/homeworks`，并显示成功或失败提示。
- 发布成功后清空作业内容和备注，保留学科、日期、老师和班级选择，方便连续发布。
- 目前没有登录保护，老师由页面临时选择；以后要改为后端从登录状态获取当前老师。
- 已通过页面实际发布一条物理作业（id=3），班级 1、2 接口都能查到。

## 6. 进度记录

| 日期 | 阶段 | 内容 | 验证结果 | 状态 |
|---|---|---|---|---|
| 前期 | Flask 基础 | 创建应用，使用内存数据实现作业筛选接口 | 班级 1、2026-12-18 返回数学作业；缺少参数返回 400 | 已完成 |
| 2026-12-19 | 模板加载 | 定位并修复模板路径问题 | `GET /` 返回 200，页面正常渲染 | 已完成 |
| 2026-12-19 | 学生页面查询 | 添加 JavaScript，实现点击查询、渲染列表和基本状态提示 | 运行中的服务返回 200 且页面包含脚本；班级 2 接口返回 2 条作业；用户已在浏览器中验证点击查询和基本状态提示通过 | 已完成 |
| 2026-12-19 | SQLite 基础 | 新建 [init_db.py](init_db.py)，生成 [homework.db](homework.db)，创建 `classes` 表并插入班级 1、2 | 已通过只读查询确认：数据库只有 `classes` 表，存在 id=1、2 两条记录 | 已完成 |
| 2026-12-19 | SQLite 一对多 | 在 init_db.py 中新增 `teachers`、`homeworks` 表，设置 `teacher_id` 外键，插入两位老师和两条测试作业 | 只读查询确认三张表存在、外键定义正确，JOIN 得到张老师/李老师 | 已完成 |
| 2026-12-19 | SQLite 多对多 | 在 init_db.py 中新增 `homework_classes` 关联表，设置联合主键与级联外键，插入三条作业—班级关联 | 重建数据库后核对四张表和三条关联；班级 1 只返回数学，班级 2 返回数学和英语，其他日期为空；级联删除测试后回滚，数据保持完整 | 已完成 |
| 2026-12-19 | 接口接入 SQLite | 将 app.py 的 `GET /api/homeworks` 改为查询 SQLite，删除内存作业列表，响应不再包含 `class_ids` | 实测班级 1 返回数学、班级 2 返回数学和英语、其他日期为空、缺少或无效参数返回 400、首页返回 200 | 已完成 |
| 2026-12-19 | 老师发布接口 | 在 app.py 新增 `POST /api/homeworks`，校验 JSON 和字段，在一个事务中写入 `homeworks` 和 `homework_classes` | 真实接口验证：合法请求返回 201，两个班都能查到新作业；空对象、缺少 class_ids、重复班级、老师/班级不存在、非字符串备注、非法 JSON 均返回 400；失败请求没有残留数据；测试作业已清理，数据库恢复为 2 条作业、3 条关联 | 已完成 |
| 2026-12-19 | 老师发布页面 | 新增 `GET /teacher` 路由与 `templates/teacher.html`，选项从数据库读取，前端调用发布接口 | `GET /teacher` 返回 200，页面显示老师和班级；用户通过页面发布 id=3 的物理作业，班级 1、2 接口均可查到 | 已完成 |
| 2026-12-19 | 模板清理 | 删除根目录旧 `index.html`，学生和老师模板统一放在 `templates/` | `GET /` 和 `GET /teacher` 均返回 200 | 已完成 |
| 2026-12-19 | 协作规范 | 创建 [AGENTS.md](AGENTS.md)，记录只读排查、授权修改、先尝试后提示等协作规则 | 文件已创建 | 已完成 |
| 2026-12-19 | 协作规范调整 | 用户确认文档类 Markdown 可由代理直接维护，程序源码和运行相关文件仍需明确授权 | 已更新 AGENTS.md 和本记录 | 已完成 |
| 2026-12-19 | 项目记录 | 创建 [PROJECT_LOG.md](PROJECT_LOG.md) | 文件已创建 | 已完成 |
| 2026-12-19 | 版本控制 | 初始化本地 Git 仓库，添加 `.gitignore`，配置本仓库提交身份并完成首次提交 | 首次提交成功，工作区干净；未配置远程仓库 | 已完成 |

## 7. 关键决定

- `homework_date` 表示作业所属日期，不是截止日期。
- 一份作业对应多个班级，数据库阶段用关联表实现多对多。
- 学生第一版不登录，只查看。
- 老师登录和权限检查放在发布、修改、删除功能之后，但后端必须做权限检查，不能只依赖前端隐藏按钮。
- 发布接口中的 `teacher_id` 暂时由请求传入，登录完成后必须改为从登录状态获取。
- `class_ids` 只是迁移到 SQLite 前的临时表示。
- 不在第一版加入文件上传、图片、通知、学生提交和完成打卡。
- 文档类 Markdown（如 `AGENTS.md`、`PROJECT_LOG.md`）可由代理直接维护；程序源码和运行相关文件仍需用户明确授权。
- 使用 Git 进行本地版本管理；`.venv/`、`__pycache__/`、`homework.db` 等环境或运行产物不提交，数据库由 `init_db.py` 重建。
- 暂不系统学习 Linux，先在 Windows 本地完成项目。

## 8. 已知问题与待改进

- 当前 `init_db.py` 不能重复运行，重复执行会因表已存在而报错。
- 日期只检查是否为空，尚未验证 `YYYY-MM-DD` 格式和日期有效性。
- 数据库缺失或表结构不正确时，接口目前会返回 500 错误，尚未专门处理。
- 老师发布页面已实现；修改、删除接口和权限检查尚未实现。
- 目前 `/teacher` 和 `POST /api/homeworks` 没有登录保护，`teacher_id` 由页面或请求传入；本地开发阶段暂时可接受，正式使用前必须修复。
- 页面还没有样式优化、手机适配和记住所选班级。
- 当前版本把非 JSON 响应或解析失败也归入“网络异常”，错误提示还可以区分得更准确。

## 9. 下一步

- [x] 在浏览器中验证学生页面点击查询及基本状态提示。
- [x] 创建 SQLite 数据库和 `classes` 表，插入两个测试班级。
- [x] 创建 `teachers` 和 `homeworks` 表，理解一对多和外键。
- [x] 创建 `homework_classes` 表，理解多对多。
- [x] 插入作业与班级的关联数据，验证按班级和日期筛选查询。
- [x] 将 `/api/homeworks` 改为从数据库查询。
- [x] 实现老师发布作业的后端接口 `POST /api/homeworks`。
- [x] 实现老师发布页面。
- [ ] 实现老师修改、删除作业。
- [ ] 加入老师登录和后端权限检查。
- [ ] 完善手机布局和记住所选班级。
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
