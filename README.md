![数据通达](docs/images/cover.svg)

# 数据通达 · 用自然语言查询业务数据

把“2025 年华东区销售额前 3 的省份”变成 **可查看的 SQL、真实数据库结果与可追溯的查询记录**。

`Python` · `FastAPI` · `React 18` · `TypeScript` · `SQLAlchemy 2` · `SQLite` · `DeepSeek` · `SSE`

[运行演示](docs/DEMO.md) · [架构与技术取舍](docs/ARCHITECTURE.md) · [API 文档](docs/API.md) · [个人主页](https://github.com/SHAAY191441990)

## 先看效果

![自然语言查询、生成 SQL 与销售额结果](docs/images/02-nl2sql-query.png)

**真实运行截图**：模型根据问题和数据库表结构生成 SQL，再查询初始化脚本中的虚构订单数据。截图中的金额来自实际 SQL 聚合，不是预填的界面数据。

<details>
<summary>查看更多截图：登录、查询历史、用户管理</summary>

**登录与身份认证**

![登录](docs/images/01-login.png)

**查询历史：问题、状态、耗时与返回行数**

![查询历史](docs/images/03-query-history.png)

**管理员操作：角色、启停状态与用户创建入口**

![用户管理](docs/images/04-user-management.png)

</details>

## 解决什么问题

业务人员往往知道想看什么数据，但不熟悉表结构与 SQL。这个项目把自助取数做成一条完整链路：输入问题，读取 Schema，生成并检查 SQL，执行查询，显示表格，保存历史。

| 功能 | 当前实现 | 代码入口 |
|---|---|---|
| 问题转 SQL | DeepSeek 兼容接口，注入实际 SQLite Schema | [nlp_service.py](backend/app/services/nlp_service.py) |
| 工作流编排 | 获取表结构 → 生成 → 校验 → 执行 → 持久化 | [query_service.py](backend/app/services/query_service.py) |
| 过程可见 | SSE 推送阶段、结果与错误 | [query.py](backend/app/api/query.py) |
| 结果呈现 | 表格、财务格式、合计行、前端 CSV 导出 | [ResultTable.tsx](frontend/src/components/chat/ResultTable.tsx) |
| 记录与管理 | 查询历史、关键词搜索、JWT 登录、管理员角色控制 | [API 目录](backend/app/api/) |

## 核心链路

```mermaid
flowchart LR
    U[业务问题] --> UI[React / Ant Design]
    UI --> API[FastAPI / JWT]
    API --> S[读取 SQLite Schema]
    S --> L[DeepSeek 生成 SQL]
    L --> V[SQL 规则校验]
    V --> DB[(示例业务数据库)]
    DB --> R[表格 / CSV / 历史记录]
    API -. SSE 阶段与结果 .-> UI
```

当前执行链路采用**一次模型调用生成 SQL**。源码中保留的抽词等实验函数不属于当前主路径；这里没有将向量召回、多 Agent 或指标看板作为已交付功能。

## 本地运行

建议环境：Python 3.12、Node.js 22+；默认使用 SQLite，不依赖 PostgreSQL、Docker 或 Redis。

```powershell
git clone https://github.com/SHAAY191441990/data-tongda.git
cd data-tongda/backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

编辑 `backend/.env`，填写自己的 `DEEPSEEK_API_KEY`，并设置独立的 `JWT_SECRET_KEY`。然后在 **backend 目录**执行：

```powershell
.\.venv\Scripts\python.exe init_db.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

另开终端，在仓库的 **frontend 目录**执行：

```powershell
npm ci
npm run dev
```

打开 [本地界面](http://localhost:5173)；[交互式 API 文档](http://127.0.0.1:8000/docs) 在后端提供。以上命令使用 PowerShell；macOS/Linux 将虚拟环境解释器路径替换为 `.venv/bin/python`，复制配置使用 `cp .env.example .env`。

初始化脚本生成 20 条虚构订单与三个本地演示账号：`admin/admin123`、`analyst/analyst123`、`user/user123`。这些账号仅用于本地体验。未填模型密钥时，可以查看登录和管理功能，自然语言查询不能生成真实业务 SQL。

**第一条演示问题**：`2025年华东区销售额前3的省份`。预期聚合结果为浙江 25,500、上海 13,500、江苏 6,500，便于对照验证。更多步骤见 [演示指南](docs/DEMO.md)。

## 工程验证

```powershell
# backend
.\.venv\Scripts\python.exe -m pytest -q
# frontend
npm run build
```

整理验证：1 项 Schema 回归测试通过；TypeScript 与 Vite 生产构建通过；实际完成登录、模型查询、历史列表与管理员页面演示。构建仍有大体积 JS chunk 提示，后续可按路由拆包。GitHub Actions 配置会在提交时执行后端测试与前端构建。

## 当前边界与下一步

这是面向业务自助取数的**可运行原型**。看板页面仍为占位；数据库元数据读取针对 SQLite；规则式 SQL 校验不能替代数据库只读账号、表/列白名单和查询资源限制。JWT 到期/撤销、SSE 多订阅与多实例状态、严格查询超时和大结果导出仍值得继续完善。页面表格与历史仅保存结果预览（最多前 100 行），不能视为全量数据下载。

公开仓库只包含源码、虚构种子数据、空密钥配置和真实演示截图；运行时数据库由本地初始化生成。
