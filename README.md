# 矿权日报 Agent

> 基于 LangGraph + MCP over HTTP SSE 的矿业情报自动化日报系统。

---

## 架构

```
用户 CLI 自然语言指令
       │
       ▼
┌─────────────────────────────────────────┐
│          Client Agent (LangGraph)        │
│  parse_prompt → fetch_all_data → assemble│
└───────┬──────────┬──────────┬───────────┘
        │ SSE      │ SSE      │ SSE
   ┌────▼────┐┌────▼────┐┌────▼────┐
   │  News   ││  PDF    ││  Price  │
   │ Server  ││ Server  ││ Server  │
   │ :8091   ││ :8092   ││ :8093   │
   └─────────┘└─────────┘└─────────┘
```

---

## 快速开始（3 步）

### 第一步：配置环境变量

```bash
cp .env.example .env
```

编辑 `.env`，填入 LLM 配置：

```env
LLM_API_KEY=sk-xxx
LLM_BASE_URL=http://localhost:20128/v1
LLM_MODEL=my-codel
```

> `LLM_BASE_URL` 指向你本地的 OpenAI 兼容 API 网关。

### 第二步：启动底层 MCP 引擎

```bash
docker-compose up -d --build
```

验证三个服务均已启动：

```bash
docker-compose ps
```

预期输出：

| 容器名 | 端口 | 状态 |
|--------|------|------|
| mining-news-server | 8091 | Up (healthy) |
| mining-pdf-server | 8092 | Up (healthy) |
| mining-price-server | 8093 | Up (healthy) |

> 如果不想用 Docker，也可以手动在三个终端分别启动：
> ```bash
> python news_server/mcp_server.py
> python pdf_server/mcp_server.py
> python price_server/mcp_server.py
> ```

### 第三步：安装 Client 依赖并生成日报

```bash
# 安装 client-agent 轻量依赖（首次运行）
pip install langchain langchain-openai langgraph httpx python-dotenv jinja2 mcp

# 触发 Agent 生成日报
python client-agent/main.py "帮我生成一份锂矿日报，关注 Pilbara 和碳酸锂价格"
```

简报将保存至 `output/reports/YYYY-MM-DD.md`。

> 仅 Client Agent 需要本地 Python 环境。3 个 MCP 引擎全程在 Docker 中运行，无需本地环境。

---

## 目录结构

```
矿权日报Agent/
├── client-agent/          # LangGraph 统筹大脑
│   ├── agent.py           # StateGraph 状态机
│   ├── main.py            # CLI 入口
│   └── template.md        # Jinja2 简报模板
├── news_server/           # MCP Server: 新闻引擎
│   ├── mcp_server.py      # FastMCP (SSE, :8091)
│   ├── fetcher.py         # RSS 抓取 + 去重
│   └── sources.json       # 信源配置
├── pdf_server/            # MCP Server: PDF 引擎
│   ├── mcp_server.py      # FastMCP (SSE, :8092)
│   └── parser.py          # pymupdf + pdfplumber 双引擎
├── price_server/          # MCP Server: 价格引擎
│   ├── mcp_server.py      # FastMCP (SSE, :8093)
│   └── sources.py         # yfinance + akshare 双源降级
├── Dockerfile             # 统一 Python 3.12 镜像
├── docker-compose.yml     # 3 服务编排
├── mcp-config.json        # MCP 端点声明
├── requirements.txt       # 统一 pip 依赖
├── .env.example           # 环境变量模板
├── .env                   # 实际密钥（已 gitignore）
└── PLAN.md                # 架构规划文档
```

---

## 关键能力

| 能力 | 实现 |
|------|------|
| 新闻搜索 | 多 RSS 源聚合 + 关键词匹配 + 缓存回退 |
| PDF 解析 | pymupdf (文本) + pdfplumber (表格)，自动路由 |
| 价格获取 | yfinance (国际) → akshare (国内/降级) |
| 自动降级 | 任一数据源失败 → 记入 errors，不中断流程 |
| 自然语言触发 | LLM 解析 prompt → 提取日期/关键词/品种 |
| 模板渲染 | Jinja2 Markdown 模板，含行情表、新闻、风险提示 |

---

## 环境要求

- Python 3.12+（仅 Client Agent，`pip install` 即可，无需 conda）
- Docker（MCP 引擎一键编排）
- LLM API 网关（`.env` 中配置 `LLM_BASE_URL`）

---

## MCP 工具验证（Claude Desktop 配置后测试）

在 Claude Desktop 中配置 3 个 SSE 端点后，分别粘贴以下语句验证：

**News Server**
> 用 news_search 搜索 Pilbara 和 lithium 相关新闻，给我 5 条

**Price Server**
> 用 price_latest 查询黄金（symbol 用 GC=F）和碳酸锂（symbol 用 lc2407）的最新价格

**PDF Server**
> 用 pdf_parse 解析 /app/pdf_data/你的文件名.pdf，提取关键内容

> *注：PDF 测试需先将 PDF 放入项目 `pdf_data/` 目录，容器内路径为 `/app/pdf_data/xxx.pdf`*

---

