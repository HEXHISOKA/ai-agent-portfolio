# 跨境电商运营 Agent（TikTok Shop 店铺经营工作台）

面向 TikTok Shop 跨境小店的经营分析 Agent：运营**在同一个对话入口用自然语言问数、看差评是否普遍、要运营建议**，同时有一套与对话同库同口径的店铺运营工作台（首页 / 每日晨报 / 异常预警 / 售后原因 / 差评主题 / 利润与定价 / 履约与库存）。

核心主张：**一个入口 + 四层**——来源路由、语义统计、只读 SQL 防线、动作确认闸门；不能把数据库和高危动作直接交给 AI，也不能拿本店数字冒充行业大盘。

## 新版能力（相对早期快照）

| 模块 | 能力 |
| --- | --- |
| 一个入口 + 四层 | 每次提问先判定 本店 `store` / 市场 `market` / 对比 `compare`；市场与对比类在 EchoTik 未接入时明确回复「未接入」并说明边界（预留 `market_query` 适配器），不混用数据 |
| 语义统计（LLM 参与判定） | 评价内容类问题：LLM 拆主题 + 同义词 + 判定标准 → 向量召回候选 → LLM 逐条核验 → 输出分子 / 分母 / 占比 + 命中明细；分母按品类 / 商品 / 全店解析，追问继承上下文 |
| NL2SQL 只读防线 | LangGraph 13 节点工作流（调度 → 路由 → 结构化 / 语义检索 / 语义统计 → 追问深化 → 组装 → 决策 → 确认闸门 → 执行）；SQL 经 sqlglot 只放行单条 SELECT 并限业务表白名单，UNION 拖库、查 users 账号密码等被拒并给可读文案 |
| 动作确认闸门 | 改价等写操作走 LangGraph `interrupt` 挂起：AI 生成建议 + 一次性确认票据，人拍板后才执行 |
| 新版运营工作台 | 默认「潮汐玻璃」首页（昨日 GMV / 退款率 / 净利率双环 / 待处理预警 / 差评主题 / 库存可售 / AI 提问）；每日晨报、异常预警闭环（认领 → 处理中 → 解决 / 重开 + 事件记录）、售后原因、差评主题自动发现、真实利润与价格底线试算、履约与库存风险；ECharts 可视化 |
| 主题与首页布局 | 5 套主题（潮汐玻璃 / 夜间指挥舱 / 报刊 / 粗野 / 黑金）与 5 套首页布局可切换，CSS 变量驱动、图表随主题重着色 |
| 单一数据源 | 商品 / 订单 / 评价 / 售后 / 广告 / 库存统一到 `tk_*` 表，首页、对话、运营台一套口径（演示库锚定业务日 2026-12-16） |
| 诚实边界 | TikTok 平台 API、飞书推送、EchoTik 等未接入处在界面明确回显「未接入」，不伪造数据与能力；P1 增长入口（内容与达人 / 市场对标 / 多语言 / 合规 / 团队报表）为规划占位 |
| 基础功能 | 登录注册、JWT 认证（`X-App-Token` 兼容网关注入 `Authorization` 的托管环境）、用户管理、个人信息、修改密码、文件上传 |

技术栈：Vue 3、Vite、Element Plus、ECharts、FastAPI、SQLAlchemy、SQLite / MySQL、LangGraph、SQLGlot、Chroma、OpenAI 兼容接口（文本 / 向量 / 视觉模型）、MCP。

## 演示数据说明

仓库内 `sql/ecom-analysis-agent.sql` 为**拟真演示数据快照**（SQLite SQL），字段概念参照 TikTok Shop Partner API，**不是任何真实店铺数据**，也不调用或冒充 TikTok 真实接口：

- 商品 20、订单 1,347、评价 401（中英文 + 4 张演示晒图）、售后 70、广告日账单 356、库存快照 40、预警 12（待处理 10 / 严重 8）；
- 演示业务日 2026-12-16：昨日 GMV $1,164.53（40 单，较 7 日均值 -13.4%）、近 7 日退款率 8.37%、净利率 11.85%（净利 $1,107.65）；
- 快照**不包含任何账号密码哈希、对话运行日志或模型配置**；首次启动后在页面注册账号即可登录（默认角色 `user`）。

## 环境要求

- Python 3.11+（开发验证使用 3.13）
- Node.js 按 `frontend/package.json` 的 `engines` 要求（`^22.18.0 || >=24.12.0`）
- 默认 SQLite 零配置；如改 MySQL 需 8.0+ 并在 `requirements.txt` 中保留 `pymysql`

## 快速开始

### 1. 后端

```bash
cd backend
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1   |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

编辑 `backend/.env`：

- 默认 SQLite：`DATABASE_URL=sqlite:///./data/ecom.db`、`QUERY_DATABASE_URL=sqlite:///./data/ecom.db`，无需安装数据库；
- **对话 / 语义检索 / 语义统计**需要配置 `LLM_*`（文本）与 `EMBEDDING_*`（向量）；`VISION_*` 可选，用于买家晒图描述；
- `JWT_SECRET_KEY` 请改成足够长的随机字符串。

还原演示库（在 `backend` 目录执行）：

```bash
python -m scripts.restore_demo_db            # 目标 data/ecom.db 不存在时写入
python -m scripts.restore_demo_db --force    # 覆盖已有本地库（会清空）
```

可选：按 `.env` 的向量模型配置重建 Chroma 语义索引（商品 20 + 评价 401 = 421 条文档）：

```bash
python -m scripts.rebuild_vector_index
```

启动后端：

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- 健康检查：<http://127.0.0.1:8000/>
- 接口文档：<http://127.0.0.1:8000/docs>

> 未配置模型 Key 也能启动并浏览运营台 / 经营首页；对话、语义统计、LLM 差评聚类会提示配置缺失或降级。未重建 Chroma 时语义检索无结果。

### 2. 前端

```bash
cd frontend
npm install
npm run dev
```

访问 <http://127.0.0.1:5173>，在登录页注册新账号即可进入（角色默认 `user`）。如需体验「用户管理」，可把账号角色改为 `admin`：

```bash
python -c "import sqlite3; c=sqlite3.connect('backend/data/ecom.db'); c.execute(\"UPDATE users SET role='admin' WHERE username='你的用户名'\"); c.commit()"
```

`frontend/vite.config.js` 已把 `/api`、`/uploads` 代理到 `127.0.0.1:8000`；`frontend/.env.development` 提供 `VITE_API_BASE_URL=http://127.0.0.1:8000`。Windows 下也可以用根目录的 `start.ps1` / `start.bat` 一键启动（需先装好后端 `.venv` 与前端 `node_modules`）。

## 目录结构

```text
ecom-agent/
├── sql/
│   └── ecom-analysis-agent.sql     # 演示数据快照（SQLite：业务表 + 数据，无账号密码/日志）
├── backend/
│   ├── app/
│   │   ├── agent/                  # LangGraph 13 节点工作流、路由、调度、interrupt 确认
│   │   ├── api/                    # auth / chat / ops / ecommerce / files / observability / patrol / semantic_debug
│   │   ├── services/               # ops_service / review_topic_service / semantic_service / data_source_service / nl2sql_service …
│   │   ├── models/                 # tk_* 运营表、ops_alerts / ops_briefings、用户、可观测性
│   │   ├── mcp_server/ mcp_client/ # MCP 工具封装（SQL / Chroma / 日志）
│   │   ├── schemas/ common/ dependencies/ utils/ vectorstore/ multimodal/
│   │   └── main.py
│   ├── scripts/
│   │   ├── restore_demo_db.py      # 还原 SQL 演示快照 → data/ecom.db
│   │   ├── rebuild_vector_index.py # 重建 Chroma 语义索引
│   │   ├── seed_tk_ops_demo.py     # 生成 TikTok 拟真运营数据（商品需已存在）
│   │   └── migrate_legacy_to_tk.py # 旧版 products/orders/reviews → tk_* 迁移（历史工具）
│   ├── uploads/review_samples/     # 4 张演示评价晒图
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/                        # Vue 3 源码（views / components / composables / layouts / assets/css）
│   │   ├── views/                  # Home / Theme / Briefing / Alerts / AfterSales / ReviewTopics / Profit / Fulfillment / Chat …
│   │   ├── components/home/        # 5 套首页布局组件（HomeTide / HomeTelemetry / HomeBulletin / HomeBrutal / HomeMaison）
│   │   ├── layouts/Layout.vue      # 侧栏 / 潮汐玻璃顶部胶囊导航 + AI 与数据 / 即将接入下拉
│   │   └── assets/css/             # theme.css（默认潮汐玻璃 token）+ themes.css（其余 4 套主题）
│   ├── package.json vite.config.js index.html
└── README.md
```

## 已知边界

- **数据来源**：本仓库只带拟真演示数据；接入真实 TikTok Shop API / EchoTik 需要自行配置并补 `data_source_service.market_query` 适配器；飞书推送当前仅记录日志并回显「飞书授权未接入」。
- **运行数据不入库**：`.env`、`data/`（SQLite、Chroma、图片描述缓存）、`logs/` 均被 `.gitignore` 排除；`uploads/` 仅保留 4 张演示评价图用于页面展示。
- **账号**：演示快照不含用户记录与密码哈希；请自行注册账号，并在部署到公网前替换 `JWT_SECRET_KEY`、修改默认端口与访问控制。
- **图片 OCR / 视觉**：可选的 `VISION_*` 仅用于评价晒图描述索引，未配置不影响文字检索与其他功能。
