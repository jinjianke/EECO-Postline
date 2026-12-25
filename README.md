# EECO-Postline · 20261225

班级作业公示系统，适用于班级多媒体电脑。使用 Python、Flask、Waitress、SQLite 和原生 HTML/CSS/JavaScript。

## Windows 运行包

[下载 20261225 首版](https://github.com/jinjianke/EECO-Postline/releases/tag/20261225) · [源代码](https://github.com/jinjianke/EECO-Postline)

下载 20261225 版本的 Windows x64 ZIP，完整解压后双击 start.bat。系统会启动本地服务，并在默认浏览器打开页面，无需安装 Python。

保持启动窗口开启，关闭窗口或按 Ctrl+C 停止服务。运行地址为 http://127.0.0.1:5000/ ，仅监听本机。已在 Windows 11 x64 验证，目标环境为 Windows 10/11 x64。

## 班级作业

- 按班级和日期查看作业，默认选择今天。
- 同一天同一学科合并为一张卡片，无作业学科不展示。
- 桌面三列、平板两列、手机单列，作业正文使用大字体。
- 弹窗内按条目发布、编辑作业，支持九科学科选择、自定义日历、备注和删除。
- 导航栏提供全屏模式、当前日期作业 TXT 导出。
- 默认数据库含班级 1 的 27 份作业，分布于 2026-11-26、11-30、12-02、12-03、12-07、12-08、12-09、12-22。可切换日期查看。

## EecoBot

独立访问 http://127.0.0.1:5000/eecobot ，主页面暂不提供入口。

包含会话切换、图片上传与粘贴、演示流式回复、停止、重新回答、复制、Markdown、数学物理公式、化学式与反应方程式渲染。

**20261225 已发布包仍提供固定演示回复。当前开发源码已加入 DeepSeek 官方图文 API 与模型切换，需要在本地 deepseek.local.json 中配置 Key 后使用，已通过 DeepSeek Flash 官方文字与图片基础联调。**会话及图片保存于当前浏览器的 IndexedDB，更换浏览器或清理网站数据不会保留这些记录。详见 [EECOBOT.md](EECOBOT.md)。

## 数据备份与更新

作业数据库为程序同目录的 homework.db。更新前停止服务并备份，把旧数据库复制到新版文件夹，替换新版默认数据库，再启动即可。

程序不会在正常启动时重复导入默认作业。缺少数据库时才创建默认数据。聊天记录目前在浏览器中，不包含在 homework.db 内。

## 从源码运行与打包

开发环境使用 Python 3.14 x64。

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
    .\.venv\Scripts\python.exe -X utf8 launcher.py

开发打包运行 build.bat。正式打包运行以下命令，输出 ZIP 和 SHA-256 校验文件。

    .\.venv\Scripts\python.exe -X utf8 build_package.py --release

Windows EXE 与静态资源一起分发。完整使用方法见 [DEPLOYMENT.md](DEPLOYMENT.md)。

## 当前限制

当前班级页面没有登录或权限控制，面向本机班级电脑使用。EecoBot 官方接口已通过基础文字与图片联调，复杂学科题目仍需实际验收。后续版本如调整数据库结构，需要提供迁移步骤。

第三方 Markdown、公式和清理组件的许可证保留于 static/vendor。

[copyright by eecojjk](https://eecojjk.cn)
