# AI Agent 实战合集

三个跑在真实场景里的 AI Agent 项目，覆盖「感知 → 抽取 → 校验 → 入库 → 追踪 → 分析」完整链路：

| 项目 | 一句话定位 | 技术栈 | 状态 |
| --- | --- | --- | --- |
| [ecom-agent/](ecom-agent/) | **跨境电商运营 Agent**：面向 TikTok Shop 小店的经营分析 Agent——一个入口 + 四层（来源路由 / 语义统计 / NL2SQL 防线 / 动作确认）+ 新版经营工作台与 5 主题 / 5 首页布局 | FastAPI · Vue 3 · LangGraph · SQLGlot · Chroma · MCP · ECharts | MVP 已上线 · [在线演示](https://ecom-analysis-console-91159.app.workbuddy.host/?sharecode=T5VCYQZDBV) |
| [cargo-ledger/](cargo-ledger/) | **货物台账 AI 助手**：为批发生意老板交付的进货出货台账，一句话自动追物流、盯行情 | Python · 腾讯文档 API · 快递鸟 · 两阶段写入门控 | 真实客户项目，已完整交付上线 |
| [doc-agent/](doc-agent/) | **智能单据自动录入系统**：单据拍照 → 结构化抽取 → 三层校验 → 入库导出 | Python · FastAPI · 视觉大模型 · 规则/勾稽/出处三层校验 | 已上线，[在线演示](https://doc-ocr-probe.app.workbuddy.host) |

## 三个项目共同的设计原则

这几个项目反复验证了同一件事：**AI 落地的瓶颈通常不在模型能力，而在业务口径、数据可信和权限边界**。所以每个项目里都能看到同一套防御性设计：

1. **模型输出只当待验证输入** —— 抽取结果必须过规则校验、数学恒等式（数量×单价=金额）、出处对齐三层闸门才允许入库；结论由服务端重算，不信模型自述。
2. **没有原始证据的数字不许进统计** —— 台账「在途 38 单」口径纠错：37 条连快递单号都没有的记录被算成在途。统计字段必须能回溯到原始记录；电商 Agent 的每条结论都带统计范围、数据来源与命中明细。
3. **AI 读自由、写受限** —— 高危动作（改表、改价、发消息）走两阶段确认：AI 先生成差异和一次性票据，人拍板后才执行。电商 Agent 的 SQL 只放行单条 SELECT 并过表白名单，写操作走 LangGraph `interrupt` 闸门。
4. **口径和数据归属写进系统，不靠模型自觉** —— 电商 Agent 先判定「本店 / 市场 / 对比」：本店问题只查本店业务库，市场与对比类在 EchoTik 未接入时明确回复「未接入」，不拿本店数字冒充大盘；语义统计由 LLM 拆题、同义词扩展、向量召回、逐条核验，分母按品类 / 商品 / 全店解析。
5. **知道什么时候不用 Agent** —— 强流程任务用固定流水线，不给模型自主发挥空间；提示词注入实测 33 个模型，2 个被图片内嵌指令改写业务字段。

## 目录结构

```text
ai-agent-portfolio/
├── ecom-agent/     # 跨境电商运营 Agent（FastAPI 后端 + Vue 3 前端 + 拟真演示数据快照）
├── cargo-ledger/   # 货物台账（后端 + Web 前端 + 运维工具）
└── doc-agent/      # 单据抽取（后端 + Web 前端 + 评测工具）
```

## 隐私说明

- 所有真实业务数据、单据照片、API 凭据**均不在本仓库中**；
- 电商项目 `ecom-agent/sql/ecom-analysis-agent.sql` 为按 TikTok Shop 字段构造的**拟真演示数据**（非真实店铺数据）；不包含账号密码哈希、对话运行日志或模型配置，运行数据在 `.env` / `data/` / `logs/` 中且已被 `.gitignore` 排除；`uploads/` 仅保留 4 张演示评价图；
- 台账凭据请参照 `cargo-ledger/config.example.json` 自行配置，`config.json` 已被 `.gitignore` 排除；
- 电商项目环境变量参照 `ecom-agent/backend/.env.example`；部署到公网前请替换 `JWT_SECRET_KEY` 并设置访问控制。
