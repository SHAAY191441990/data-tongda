# 数据通达 API 速览

完整可交互定义以运行后的 [Swagger UI](http://127.0.0.1:8000/docs) 为准。

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 服务状态 |
| POST | `/api/auth/login` | JSON 用户名/密码，返回 JWT 与用户信息 |
| GET | `/api/auth/me` | 当前用户 |
| POST | `/api/query/ask` | `{"question":"2025年华东区销售额前3的省份"}`，返回 query_id |
| GET | `/api/query/{query_id}/stream` | SSE 过程与结果，校验记录归属 |
| GET | `/api/query/{query_id}/result` | 查询状态及预览 |
| GET | `/api/query/{query_id}/export` | 重执行已保存 SQL 并导出，仍需完善资源限制 |
| GET | `/api/history` | 分页/关键词筛选自己的历史 |
| GET | `/api/history/{history_id}` | 自己的单条记录 |
| GET / POST | `/api/admin/users` | 管理员列出/创建用户 |
| PUT | `/api/admin/users/{user_id}/role` | 管理员修改角色 |
| PUT | `/api/admin/users/{user_id}/status` | 管理员启用/禁用用户 |

常规接口使用 `Authorization: Bearer <token>`。浏览器当前通过查询参数为 EventSource 传递令牌，该方案只作为原型实现；不要把带令牌的 URL 放入公开截图或日志。

页面上的 CSV 按钮导出的是当前前端结果表；它和后端 `/export` 的重新执行逻辑是两个不同路径。预览最多前 100 行，不能把截图中的预览行数解释为下载了全部业务数据。
