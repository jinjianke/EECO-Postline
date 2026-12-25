# EecoBot 运行状态与工具扩展方案

## 第一阶段已接入

输入框的联网搜索开关默认关闭，按会话保存，当前支持 DeepSeek Flash。切换到不支持联网的模型时自动关闭并禁用开关。

开启后声明官方 deepseek_web_search 与 deepseek_read_url，搜索和网页读取由 DeepSeek 执行。本阶段关闭 thinking，不输出或存储推理正文。是否实际搜索由模型决定，开关开启不代表本轮一定执行过搜索。

官方参考为 https://api-docs.deepseek.com/guides/web_tools/ ，当前官方说明网页工具本身不单独收费，模型 token 仍计费，后续以官方规则为准。

运行状态由公开生命周期与工具事件驱动，不用定时动画模拟未发生的动作。完整过程存入会话消息 steps，正常情况下折叠展示，可展开查看。

## 状态注册表

唯一后端定义位于 agent_events.py，配置接口返回 agent_states，前端使用同一套状态名称及 implemented 标记。

| 状态 | 页面文字 | 触发证据 | 当前阶段 |
| --- | --- | --- | --- |
| submitting | 正在发送 | 前端开始发送本轮 | 已接入 |
| waiting | 等待模型响应 | 请求已发出或等待上游输出 | 已接入 |
| searching | 正在搜索 | 官方 search 工具事件 | 已接入 |
| reading_web | 正在读取网页 | 官方 read_link/open_page/find_in_page 事件 | 已接入 |
| generating | 正在生成回答 | 收到正式回答片段 | 已接入 |
| completed | 已完成 | 收到流结束事件 | 已接入 |
| failed | 运行失败 | HTTP、网络或流错误 | 已接入 |
| stopped | 已停止 | 用户取消或恢复未完成会话 | 已接入 |
| opening_file | 正在打开文件 | 将来实际打开本地或上传文件的任务 | 预留 |
| reading_file | 正在读取文件 | 将来文件读取任务 | 预留 |
| extracting_document | 正在解析文档 | 将来 PDF/Office/文本抽取任务 | 预留 |
| reading_homework | 正在读取当天作业 | 将来作业查询任务 | 预留 |
| running_tool | 正在执行工具 | 将来经过允许的本地工具任务 | 预留 |
| awaiting_confirmation | 等待操作确认 | 将来确需用户批准的具体操作 | 预留 |

预留项 implemented 为 false，后端 status_event 不允许发出，前端也拒绝显示。当前没有接入文件读取、作业查询或通用工具执行，不建立虚构的执行状态。

## 公开事件协议

每个回答内的步骤以 step_id 区分。工具步骤使用 web-步骤索引-调用索引，支持同一轮多个并行调用。

- type 为 agent_status。
- state 是注册表中的状态键。
- step_id 是该回答内稳定的步骤标识。
- phase 为 running、completed、failed、stopped。
- detail 只放搜索词、网页地址或未来任务允许公开的简短描述，不含 Key、系统提示词或推理正文。

事件由前端请求生命周期或后端正式工具适配器产生，不从模型自由文本中猜测状态。重复事件更新同一个步骤，失败或停止后结束尚在运行的步骤。后续新增工具时，先接好实际任务事件，再把该状态标记为 implemented。

## DeepSeek 事件适配

web_events.py 匹配官方 call_started 与 call_completed。同一调用完成事件可能只带 index/id/status/sources，需要缓存开始事件中的类型和 action，不能假定每个事件都包含完整字段。

- search 映射 searching。
- read_link、open_page、find_in_page 映射 reading_web。
- completed/failed 对应步骤成功或失败。
- 未知动作和推理事件不展示为公开步骤。

最终 delta.server_tool_calls 中保留工具、页信息及 opaque signature 以支持多轮链接上下文；删除 reasoning_content，不在运行过程显示推理。前端 IndexedDB 保存该元数据，后续只在 Flash 下带回后端。

## 引用与会话保存

- 回答的 annotations 提取为可点击参考来源。
- 已完成网页读取的 page 也作为实际读取来源显示，不把所有搜索结果都当成回答引用。
- 链接只接受 http/https，不允许带账号密码的 URL，不接受 javascript/file 链接。
- 部分真实回答仍带 citationurl 标记，前端将其转为指向本条参考来源列表的入口，不猜测不同编号与网页的一一对应关系。
- 复制回答时附带参考来源；原始回答正文和工具签名仍用于多轮上下文。
- sources、steps、runState、server_tool_calls 随消息存入当前浏览器 IndexedDB。
- 历史演示、失败、停止的回答不作为正常模型上下文。
- 阶段尚在运行时刷新页面，会在恢复后标记已停止，不继续显示为进行中。

## 后续 Agent 能力接入顺序

1. 接入文件时，先定义文件标识、允许访问范围、读取结果和失败事件，再开放 opening_file/reading_file。
2. PDF、Office 等解析复用 extracting_document，显示文件名与结果摘要，执行结果由真正的解析器产生。
3. 引用班级作业时使用 reading_homework，按明确班级和日期查询，不默认读取所有本地内容。
4. 新增工具时建立专用适配器与允许列表，必要时复用 running_tool。
5. 如某项实际操作需要用户确认，再接 awaiting_confirmation，批准与取消均需明确终态。当前不增加无关批准流程。

## 验证

- 17 项后端测试覆盖默认关闭、不支持模型拒绝、分片工具事件、完成事件缺少 action、来源链接过滤、签名上下文与预留状态禁用。
- 真实官方联网调用已验证正在搜索、正在读取网页、正在生成回答及来源返回。
- 隔离浏览器验证运行过程完成、来源点击入口、刷新恢复、签名回传和手机布局。
- 模拟请求验证停止、失败和拒绝未接入文件状态，不额外调用官方 API。
- 尚未实现深度思考搜索、本地文件与当天作业访问，也未重新发布 GitHub 安装包。
