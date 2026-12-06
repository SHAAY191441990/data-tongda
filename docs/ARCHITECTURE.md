# 数据通达：架构与技术取舍

## 从一个问题到一张结果表

1. React 页面调用 `POST /api/query/ask`。后端鉴权并先创建历史记录，返回 `query_id`。
2. 后台查询任务使用独立的应用数据库会话与业务数据库会话，减少请求结束后复用会话的问题。
3. `get_schema_context()` 查询 SQLite 元数据，取出表名、列名、类型和约束，作为生成 SQL 的上下文。
4. `generate_sql_direct()` 调用 DeepSeek。提示词约束 SELECT、中文列别名与聚合规则；服务随后清理 SQL 并做规则检查。
5. 执行查询并记录状态、SQL、耗时、结果行数与前 100 行预览。前端通过 SSE 取得阶段与结果。

两个数据库承担不同职责：`data_tongda.db` 保存用户与查询历史，`business_db.db` 保存虚构订单。它们都在运行 `init_db.py` 时生成，没有随仓库发布。

## 为什么这样选

| 选择 | 得到什么 | 付出的代价 |
|---|---|---|
| 单次模型调用 + Schema 上下文 | 主链路短、易观察，便于定位生成与执行的问题 | 大 Schema、字段同义词与复杂业务语义仍需专门处理 |
| SSE | 浏览器可实时接收过程事件，HTTP 集成直观 | 当前队列只在单进程内，重连、广播与清理需要进一步设计 |
| SQLAlchemy 异步会话 | 把用户/历史持久化与目标查询组织在统一数据库接口下 | 元数据读取仍用了 SQLite 专属语法，不能只改连接串就宣称兼容任意数据库 |
| React + Ant Design | 快速完成表格、权限页面与交互 | UI bundle 较大，可继续做路由懒加载 |
| 本地 SQLite | 演示环境容易复现，种子数据可核对 | 并发和权限边界不能直接类比生产数据库 |

## 一个实际修复

原先过滤内部表时使用 `name NOT LIKE '_%'`。SQLite 的 LIKE 中 `_` 代表任意单字符，这个条件会把普通表也排除，使 Schema 为空。公开版改为 GLOB 的字面下划线匹配，并用内存数据库验证普通 `orders` 表可见、`_internal` 和 `sqlite_sequence` 不可见。

测试入口：[test_schema_context.py](../backend/tests/test_schema_context.py)。前端阶段标签也已调整为当前实际的四个阶段。

## 读源码的推荐顺序

1. [查询 API](../backend/app/api/query.py)：鉴权、后台任务与 SSE。
2. [流水线](../backend/app/services/query_service.py)：状态流转与数据库写入。
3. [模型调用](../backend/app/services/nlp_service.py)：Schema 与提示词。
4. [SQL 校验](../backend/app/services/sql_validator.py)：现有防护及其边界。
5. [前端 SSE Hook](../frontend/src/hooks/useSSE.ts) 与 [查询 Store](../frontend/src/store/queryStore.ts)：事件如何变成页面状态。

## 继续演进时优先处理

先明确只读数据库账号、查询白名单、真实的超时/资源限制、令牌生命周期和日志脱敏，再增加更复杂的自然语言能力。SSE 目前通过 URL 查询参数传递令牌，公开部署时应改用适当的认证传输方式并避免令牌进入访问日志。模型不可用时当前返回提示性 SQL，后续应把“模型不可用”表达成独立业务错误。历史详情的列名恢复与大结果导出也需要完善。
