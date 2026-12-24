# 跨境电商 AI 智能客服与运营 Agent 平台

面向跨境电商（亚马逊 / TikTok Shop）的 AI 智能客服与运营自动化演示平台，示例业务为宠物配套用品跨境电商（自动喂食器、智能饮水机、猫砂盆、牵引绳、宠物服装、清洁护理等，含宠物种类/体型/年龄适配与材质安全咨询场景）。

> **如实说明**：本项目全部使用**模拟数据**（模拟订单、模拟物流、模拟评论、模拟知识库），未接入任何真实店铺、真实客户数据或真实密钥。项目由需求提出者负责需求定义、业务场景梳理与验收，代码实现由 AI 协作完成（AI 协作开发）。

## 功能一览

| 模块 | 功能 |
|---|---|
| RAG 知识库问答 | 44 条模拟知识文档（36 中文 + 8 英文）（产品资料 / 适配咨询 / 使用说明 / 售后政策 / 物流政策 / 支付与优惠 / 故障排查），文档切分 + TF-IDF 与向量余弦混合检索（本地向量索引落盘），回答附引用来源与相似度，低置信度自动转人工 |
| Agent 工作流 | 意图识别（售前咨询 / 适配咨询 / 使用售后 / 订单查询 / 物流查询 / 退换货 / 投诉 / 转人工）、多轮对话上下文（记住订单号追问物流）、工具调用、转人工机制 |
| 工具调用 | 模拟订单查询 API、模拟物流查询、退换货/投诉工单创建（SQLite 落盘） |
| 运营自动化 | 40 条商品评论批量分析（情感分布、问题分类统计、产品评分）、运营日报自动生成（Markdown 报表） |
| 效果评估 | 内置 56 条评测集（问题 + 期望意图 + 期望要点），一键运行输出意图识别准确率、知识命中率、转人工率 |
| Web 界面 | 单页应用十一视图：客服对话 / 知识库 / 工单 / 运营报表 / 效果评估 / 工作流编排 / 竞品选品 / 库存备货 / 模型与提示词 / Badcase闭环 / 权限与日志 |
| 大模型接入层 | OpenAI 兼容 API 客户端（环境变量 `LLM_API_KEY`/`LLM_BASE_URL`/`LLM_MODEL`，支持 DeepSeek/通义/豆包等），提示词模板管理（客服/运营/分析三类，页面可查看编辑），无 Key 自动回退本地检索，页面显示模型状态 |
| 向量检索 | 文档向量化（256 维特征哈希 Embedding）+ 余弦相似度，本地向量索引落盘 `data/vector_index.json`，与 TF-IDF 混合排序；`LocalVectorStore` 接口（upsert/search/delete）与向量数据库对齐，可替换 Milvus/Chroma/pgvector |
| 多语言客服 | 中英文自动识别，英文问题英文回复（英文知识条目 + 英文模板），覆盖售前/适配/订单/物流/退换货/投诉/转人工 |
| 工作流编排 | 页面可视化 9 节点 Agent 工作流（入口→安全拦截→语言识别→意图→RAG/工具→转人工判断→生成→评估），可导出 n8n workflow.json 骨架与 Coze 搭建清单 |
| 竞品与选品分析 | 模拟竞品数据（价格/评分/月销/卖点/弱点），品类格局、份额、选品机会评分、图表数据与 Markdown 报告；支持 CSV 导入竞品数据（采集通道） |
| 库存与备货 | 模拟 SKU 库存/日均销量/补货周期，库存预警分级（紧急/预警/健康）与补货量建议报表 |
| 权限与安全治理 | 角色登录（管理员/运营/客服）、接口权限校验、操作日志记录与查看、敏感词与越界请求拦截转人工 |
| Badcase 闭环 | 对话问题标记 badcase 并填期望回答，列表管理与状态流转，自动纳入评测集回归评估 |
| Docker 部署 | `Dockerfile` + `docker-compose.yml` 一键部署 |

## 架构

```mermaid
flowchart LR
    U[用户/运营] --> WEB[Web 单页应用<br/>static/index.html]
    WEB --> API[REST API<br/>app/server.py 标准库 http.server]
    API --> AGENT[Agent 工作流<br/>app/agent.py 意图识别/多轮上下文/转人工]
    AGENT --> RAG[RAG 检索<br/>app/rag.py 切分+TF-IDF]
    AGENT --> TOOLS[工具层<br/>app/tools.py 订单/物流/工单]
    RAG --> KB[(知识库<br/>app/data.py 36条模拟文档)]
    TOOLS --> DB[(SQLite 工单库)]
    API --> OPS[运营自动化<br/>app/ops.py 评论分析/日报]
    API --> EVAL[效果评估<br/>app/evaluation.py 56条评测集]
```

## 与岗位 JD 关键词对照

| JD 要求 | 本项目对应实现 |
|---|---|
| RAG / 检索增强生成、知识库构建 | `app/rag.py` 文档切分、TF-IDF 检索、引用溯源；知识库可在线新增 |
| Agent 工作流、多轮对话 | `app/agent.py` 意图路由、会话上下文、工具调用链 |
| 提示词工程 | 回答生成层 `generate_answer()` 预留 LLM 接入点，约束「仅依据检索上下文回答并标注引用」 |
| Python / API 接口 / 系统集成 | Python 标准库实现 REST API（零依赖），订单/物流工具模拟第三方系统对接 |
| 跨境电商运营自动化（亚马逊/TikTok） | 模拟双渠道订单、评论批量分析、运营日报自动生成 |
| 数据处理与报表自动生成 | `app/ops.py` 评论情感/问题分类统计、Markdown 日报 |
| 模型效果评估（准确率/转人工率） | `app/evaluation.py` 56 条评测集，一键输出三项指标 |
| Dify / Coze / n8n 工作流理解 | 本项目以代码实现同类工作流编排（意图→检索/工具→生成→转人工），节点逻辑可平移至低代码平台 |
| 智能客服体系（售前/售中/售后、人机协作） | 售前咨询、宠物适配、订单物流、退换货、投诉、转人工全链路 |
| 向量数据库 / 安全治理（优先条件） | `app/vectorstore.py` 本地向量索引 + 余弦检索，接口可替换 Milvus/Chroma；`app/security.py` 角色权限、操作日志、敏感词拦截、低置信转人工 |
| 企业知识库 / OA·ERP·CRM 系统集成 | 知识库在线维护；订单/物流/工单工具模拟 ERP/CRM 接口对接，REST API 可对接 OA 审批与消息推送 |
| 模型调用优化 / 提示词策略 | `app/llm.py` OpenAI 兼容客户端 + 三类提示词模板可在线编辑，无 Key 回退本地 |
| 竞品采集 / 选品调研 | `app/competitor.py` 竞品数据模型 + CSV 导入通道（生产可接爬虫/API 定时采集），选品机会评分报告 |
| 供应链调度 / 备货节奏 | `app/inventory.py` 库存预警与补货量计算报表 |
| Coze / Dify / n8n 低代码工作流 | `app/workflow.py` 节点编排可视化 + n8n workflow.json 导出 + Coze 搭建清单 |
| 英文/多语言智能客服 | `app/i18n.py` 语言识别 + 英文意图规则 + 英文知识条目与模板回复 |
| 错误回答 badcase 分析优化 | `app/badcase.py` badcase 标记→期望沉淀→纳入评测集回归闭环 |
| 效果评估指标体系 | 意图准确率 / 知识命中率 / 转人工率一键评估，含 badcase 回归样本 |

## 启动方法

环境要求：Python 3.10+，**零第三方依赖**（本机未装 FastAPI，故采用标准库实现，保证可直接启动）。

```bash
cd crossborder-ai-agent
./start.sh            # 或 python3 run.py 8765
# 浏览器打开 http://127.0.0.1:8765
```

### 模拟登录账号（权限演示）

| 账号 | 密码 | 角色 | 权限 |
|---|---|---|---|
| admin | admin123 | 管理员 | 全部（含提示词编辑、操作日志） |
| ops | ops123 | 运营 | 知识写入、竞品导入、Badcase、评估 |
| service | service123 | 客服 | 对话、Badcase 标记 |

聊天与查询免登录；写入类操作需在页面顶部登录后进行。

### 大模型接入（可选）

```bash
LLM_API_KEY=你的Key LLM_BASE_URL=https://api.deepseek.com/v1 LLM_MODEL=deepseek-chat python3 run.py 8765
# 通义千问兼容模式: LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1 LLM_MODEL=qwen-plus
# 豆包(火山方舟):  LLM_BASE_URL=https://ark.cn-beijing.volces.com/api/v3 LLM_MODEL=<接入点ID>
```

未配置 Key 时自动回退本地检索回答，全部功能仍可演示。密钥只走环境变量，切勿写入仓库。

### Docker 部署

```bash
docker compose up --build        # 或 docker build -t pet-agent . && docker run -p 8765:8765 pet-agent
# 浏览器打开 http://127.0.0.1:8765
```

## API 一览

| 接口 | 说明 |
|---|---|
| `POST /api/chat` | 客服对话 `{message, session_id}`，返回意图、回答、引用、工具调用、是否转人工 |
| `GET /api/knowledge` / `POST /api/knowledge` | 知识库查看 / 新增条目（立即参与检索） |
| `GET /api/tickets` | 工单列表 |
| `GET /api/orders/{id}` / `GET /api/logistics/{id}` | 模拟订单 / 物流查询 |
| `GET /api/ops/reviews` / `GET /api/ops/report` | 评论分析 / 运营日报 |
| `POST /api/eval/run` | 运行评测集（含 badcase 回归样本），返回指标与明细 |
| `POST /api/login` | 角色登录，返回令牌（写入类接口需 `Authorization: Bearer <token>`） |
| `GET /api/llm/status` / `GET·POST /api/prompts` | 模型状态 / 提示词模板查看与编辑（编辑需管理员） |
| `GET /api/vector/stats` / `POST /api/vector/rebuild` | 向量索引状态 / 重建 |
| `GET /api/workflow` / `GET /api/workflow/export/n8n` / `.../coze` | 工作流节点 / n8n 导出 / Coze 清单 |
| `GET /api/competitor` / `POST /api/competitor/import` | 竞品选品分析 / CSV 导入（需运营以上） |
| `GET /api/inventory` | 库存预警与补货建议 |
| `GET·POST /api/badcases` / `POST /api/badcases/status` | Badcase 列表 / 标记 / 状态流转 |
| `GET /api/logs` | 操作日志（需管理员） |

## 测试与评测结果（本机实测，2026-12-24）

```bash
python3 -m unittest discover -s tests -v   # 33 个测试全部通过（原有17 + 新增16）
```

评测集实测指标（56 条自建模拟问题集，属自测结果，不代表真实业务效果）：

- 意图识别准确率：**100%（56/56）**
- 知识/要点命中率：**100%（56/56）**
- 转人工率：**14.3%（8/56）**，均为投诉/转人工类问题的预期转接

说明：评测集为项目自建，问题表述与规则/知识库同源，指标偏乐观；真实上线需用真实咨询日志构建独立评测集并持续复盘错例。

## 升级路径（生产化）

- Embedding 替换为模型 API 向量（text-embedding 等），向量存储替换为 Milvus/Chroma/pgvector——`LocalVectorStore` 接口已对齐；
- 订单/物流/工单工具替换为真实 ERP/CRM/平台 API，客服渠道接入亚马逊/TikTok/独立站消息接口；
- 竞品 CSV 导入替换为爬虫/API 定时采集；库存数据对接 WMS；
- 登录替换为企业 SSO/OA 账号，操作日志落审计库。

## 目录结构

```
crossborder-ai-agent/
├── run.py / start.sh        # 启动入口
├── app/
│   ├── data.py              # 模拟数据：36条知识文档、8个订单、物流、40条评论
│   ├── rag.py               # 文档切分 + TF-IDF 检索
│   ├── agent.py             # 意图识别、多轮上下文、工具调度、转人工
│   ├── tools.py             # 订单/物流模拟API、SQLite 工单
│   ├── ops.py               # 评论分析、运营日报
│   ├── evaluation.py        # 56条评测集与指标计算（+badcase回归）
│   ├── llm.py               # 大模型接入层 + 提示词模板管理
│   ├── vectorstore.py       # 本地向量索引（可替换Milvus/Chroma）
│   ├── i18n.py              # 中英文识别与英文客服模板
│   ├── workflow.py          # 工作流编排定义 + n8n/Coze导出
│   ├── competitor.py        # 竞品与选品分析、CSV导入
│   ├── inventory.py         # 库存预警与补货建议
│   ├── security.py          # 角色权限、操作日志、敏感词拦截
│   ├── badcase.py           # Badcase闭环
│   └── server.py            # REST API + 静态页面服务
├── static/index.html        # 十一视图单页应用
├── tests/                   # 33 个自动化测试
├── Dockerfile / docker-compose.yml
└── data/                    # 运行时生成（工单库/向量索引/日志/badcase）
```
