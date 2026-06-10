# PLAN.md — 矿权日报 Agent 开发规划 (v1.1)

## 架构总览

```
矿权日报Agent/
├── news-server/          # MCP over HTTP SSE Server: 新闻数据抓取与解析
│   ├── mcp_server.py     # FastAPI + sse-starlette 入口
│   ├── fetcher.py        # 爬虫与去重逻辑
│   └── sources.json      # 信源配置
├── pdf-server/           # MCP over HTTP SSE Server: PDF 文档解析与结构提取
│   ├── mcp_server.py     # FastAPI + sse-starlette 入口
│   └── parser.py         # 解析器实现（pymupdf + pdfplumber）
├── price-server/         # MCP over HTTP SSE Server: 矿产价格/行情数据获取
│   ├── mcp_server.py     # FastAPI + sse-starlette 入口
│   └── sources.py        # 数据源映射与获取逻辑
├── client-agent/         # Client Agent: 基于 LangGraph State Graph 的 Agent 大脑
│   ├── agent.py          # LangGraph State Graph 定义与编排
│   └── template.md       # Markdown 简报模板
├── docs/                 # 项目文档
│   ├── delivery_standards.md
│   ├── skills_workflow.md
│   └── tech_stack.md
├── superpowers/          # 技能生态目录
├── mcp-config.json       # MCP 服务注册与连接配置（必须包含）
├── docker-compose.yml    # 一键启动全部 MCP Server + Client
├── .env                  # 环境变量（密钥，已忽略入库）
├── .env.example          # 环境变量模板
├── requirements.txt      # 统一 pip 依赖
├── PLAN.md               # 本规划文档
└── .gitignore
```

---

## 通信协议

所有 MCP Server 均通过 **HTTP SSE (Server-Sent Events)** 协议对外暴露 MCP 接口。

- 传输层：FastAPI 提供 HTTP 路由
- 事件层：sse-starlette 推送 SSE 事件流
- 协议层：MCP JSON-RPC 2.0 over SSE

Client Agent 通过 MCP Client SDK 以 SSE 连接每个 Server。

---

## 开发节点（微服务拆分）

### 节点 1：`pdf-server` — PDF 解析 MCP over HTTP SSE Server

**职责：** 提供 PDF 文档读取、结构化提取、表格解析能力。

**技术栈：**
- **FastAPI + sse-starlette** — MCP over HTTP SSE 传输层
- `pymupdf` — PDF 正文提取（主路径）
- `pdfplumber` — 表格结构识别（备用路径）
- 自动降级策略：pymupdf 不可用时回退 pdfplumber

**暴露接口（MCP Tools）：**

| 工具名 | 入参 | 返回 |
|--------|------|------|
| `pdf_extract` | `file_path` (str) | 提取的纯文本 |
| `pdf_extract_tables` | `file_path` (str) | 结构化表格数据，**严格对齐 NI 43-101 规范**，返回字段包括：矿石量 (`ore_volume` Mt)、品位 (`grade` g/t)、金属量 (`metal_content`)，结构如下： |

```json
{
  "tables": [
    {
      "resource_type": "Proven",
      "ore_volume": 1250.5,
      "ore_volume_unit": "Mt",
      "grade_cut_off": 0.5,
      "grade": {
        "Au": {"value": 3.42, "unit": "g/t"},
        "Ag": {"value": 45.6, "unit": "g/t"}
      },
      "metal_content": {
        "Au": {"value": 136.6, "unit": "tonnes"},
        "Ag": {"value": 1815.0, "unit": "tonnes"}
      }
    }
  ]
}
```

**关键设计约束：**
- 所有路径使用 `pathlib.Path` 构造，POSIX 风格，严禁硬编码 Windows 盘符
- 支持 Docker 容器内路径与 WSL 挂载路径
- 异常时自动切换解析引擎，不向上抛未处理异常
- 表格解析失败时，仍返回已提取的正文文本

---

### 节点 2：`price-server` — 矿产价格 MCP over HTTP SSE Server

**职责：** 获取矿产/大宗商品市场实时与历史价格数据。

**技术栈：**
- **FastAPI + sse-starlette** — MCP over HTTP SSE 传输层
- `yfinance` — Yahoo Finance 数据（Plan A）
- `akshare` — A 股/大宗商品数据（Plan B）
- 自动降级策略：Plan A 限流或不可用时切换 Plan B

**暴露接口（MCP Tools）：**

| 工具名 | 入参 | 返回 |
|--------|------|------|
| `price_latest` | `symbol` (str), `commodity` (str) | 最新价格 + 涨跌幅 |
| `price_history` | `symbol` (str), `period` (str) | 历史价格序列 |
| `price_trend` | `symbol` (str), `days` (int) | 趋势分析摘要 |

**关键设计约束：**
- 统一内部 ticker 映射表（如 "铜" → `CU=F` / 相应 akshare 代码）
- 网络异常自动重试（3 次指数退避）+ Plan B 切换
- 所有时间序列统一为 UTC 时间戳

---

### 节点 3：`news-server` — 新闻数据 MCP over HTTP SSE Server

**职责：** 从多个信源抓取、去重、摘要化矿权相关新闻。

**技术栈：**
- **FastAPI + sse-starlette** — MCP over HTTP SSE 传输层
- `httpx` / `requests` — HTTP 请求
- `bs4` (BeautifulSoup) — HTML 解析
- RSS feed 列表作为信源配置

**暴露接口（MCP Tools）：**

| 工具名 | 入参 | 返回 |
|--------|------|------|
| `news_fetch` | `date` (str, ISO), `tags` (list[str]) | 新闻列表 (title, summary, url, source) |
| `news_search` | `keywords` (list[str]), `limit` (int) | 关键词搜索新闻 |
| `news_summary` | `article_text` (str) | 大模型摘要（由 Client Agent 传入原文） |

**关键设计约束：**
- 信源列表从 `sources.json` 配置文件读取，禁止硬编码
- 返回结果统一结构：`{title, summary, url, source, published_at, tags}`
- 去重策略：URL + 标题相似度（hash 去重）

---

### 节点 4：`client-agent` — 客户端统筹 Agent (LangGraph State Graph)

**职责：** 接收 CLI 自然语言指令，驱动 LangGraph State Graph 状态机，协调调用 3 个 MCP over HTTP SSE Server，组装生成 Markdown 简报。

**技术栈：**
- **LangGraph** (基于 `langgraph.graph.StateGraph`) — Agent 大脑，状态机编排
- **FastAPI + sse-starlette** — 可选：提供 HTTP SSE 接口供外部调用
- `httpx` — 作为 MCP SSE Client 调用各 Server
- `jinja2` — Markdown 简报模板引擎

**LangGraph State Graph 定义：**

```python
from langgraph.graph import StateGraph, END
from typing import TypedDict, Annotated
import operator

class AgentState(TypedDict):
    user_prompt: str                          # 用户自然语言指令
    target_date: str                          # 目标日期（ISO）
    news_data: list[dict]                     # 新闻数据
    price_data: dict[str, any]                # 价格数据
    pdf_reports: list[dict]                   # PDF 解析结果
    markdown_draft: str                       # Markdown 草稿
    markdown_final: str                       # 最终简报
    errors: list[dict]                        # 各 Server 调用错误记录

# 构建状态图
workflow = StateGraph(AgentState)

# 节点定义
workflow.add_node("parse_prompt", parse_user_prompt)    # 解析自然语言指令
workflow.add_node("fetch_news", call_news_server)       # 调用 news-server
workflow.add_node("fetch_prices", call_price_server)    # 调用 price-server
workflow.add_node("fetch_pdfs", call_pdf_server)        # 调用 pdf-server（如有）
workflow.add_node("assemble", assemble_markdown)        # 组装简报
workflow.add_node("validate", validate_markdown)        # 校验格式

# 边与条件路由
workflow.set_entry_point("parse_prompt")
workflow.add_edge("parse_prompt", "fetch_news")
workflow.add_edge("parse_prompt", "fetch_prices")
workflow.add_edge("parse_prompt", "fetch_pdfs")
# fetch_* 三个节点可并行（StateGraph 天然支持 fan-out）
workflow.add_conditional_edges(
    "fetch_news",   # 任一 fetch 节点完成后
    lambda state: "assemble",
    {"assemble": "assemble", "error": END}
)
workflow.add_edge("assemble", "validate")
workflow.add_edge("validate", END)
```

**触发机制：** CLI 自然语言指令驱动

```bash
# 用户通过 CLI 输入自然语言触发
python -m client-agent "生成 2026-06-09 的矿权日报，重点关注金矿储量数据"

# 或交互式
python -m client-agent --interactive
>>> 生成今天的矿权简报
```

**核心流程：**
```
CLI 自然语言指令 (user_prompt)
  │
  ▼
parse_prompt — 提取目标日期、关注标签、是否包含 PDF 报告
  │
  ├─► call_news_server(date=target_date) ──┐
  ├─► call_price_server(...) ──────────────┤
  └─► call_pdf_server(report_dir=...) ─────┤
  │    (三个节点并行 fan-out)                │
  ▼                                        ▼
assemble — 将 news/price/pdf 数据填入 Markdown 模板
  │
  ▼
validate — 校验 Markdown 格式完整性
  │
  ▼
写入 output/reports/{date}.md
```

**暴露接口（对外 API）：**

| 接口 | 说明 |
|------|------|
| `CLI: python -m client-agent "<prompt>"` | 自然语言触发生成简报 |
| `CLI: python -m client-agent --list` | 列出已生成的简报 |
| `CLI: python -m client-agent --interactive` | 交互模式 |

> **无"每日定时触发"。** 触发完全由用户通过 CLI 自然语言指令驱动。

**关键设计约束：**
- 简报输出目录统一为 `output/reports/{date}.md`
- 模板与内容分离，支持主题切换
- 网络调用整体超时控制（默认 30s/server）
- 每个 Server 调用失败时记录到 `state.errors`，不中断整体流程，简报中标注"数据获取失败"
- LangGraph Checkpointer：支持对话中断恢复（可选，Phase 2 考虑加入）

---

## 开发顺序与依赖

```
Phase 1: pdf-server          ← 无依赖（底座，Client 依赖）
Phase 2: price-server        ← 无依赖（独立数据源）
Phase 3: news-server         ← 无依赖（独立数据源）
Phase 4: client-agent        ← 依赖 Phase 1-3 全部就绪（LangGraph State Graph 编排）
Phase 5: 集成联调            ← docker-compose 一键验证全流程
```

> Phase 1-3 相互独立，可并行开发。

---

## 必须文件清单

| 文件 | 职责 | 归属 |
|------|------|------|
| `mcp-config.json` | MCP Server 注册与连接配置（SSE 端点 + 工具列表） | 根目录 |
| `docker-compose.yml` | 一键启动全部 MCP Server + Client | 根目录 |
| `.env.example` | 环境变量模板（密钥占位） | 根目录 |
| `requirements.txt` | 统一 pip 依赖声明 | 根目录 |
| `.gitignore` | **忽略 `__pycache__/`, `.venv/`, `.env`, `.vscode/`, `.idea/`, `.workbuddy/` 等企业/本地私有目录与构建产物** | 根目录 |
| `pdf-server/mcp_server.py` | PDF Server FastAPI + sse-starlette 主入口 | pdf-server |
| `pdf-server/parser.py` | 解析器实现（pymupdf + pdfplumber） | pdf-server |
| `price-server/mcp_server.py` | 价格 Server FastAPI + sse-starlette 主入口 | price-server |
| `price-server/sources.py` | 数据源映射与获取逻辑 | price-server |
| `news-server/mcp_server.py` | 新闻 Server FastAPI + sse-starlette 主入口 | news-server |
| `news-server/fetcher.py` | 爬虫与去重逻辑 | news-server |
| `news-server/sources.json` | 信源配置 | news-server |
| `client-agent/agent.py` | LangGraph State Graph 定义与 Agent 主逻辑 | client-agent |
| `client-agent/template.md` | Markdown 简报模板 | client-agent |

---

## 技术铁律回顾

1. **路径兼容：** 所有代码使用 `pathlib.Path` 构造路径，POSIX 风格，禁止硬编码 Windows 盘符
2. **无硬编码：** 模型名、API Key、端口号一律走 `.env` 或配置文件
3. **自动降级：** PDF 双引擎、价格双数据源，降级对用户透明
4. **错误处理：** 每个 MCP Server 必须 catch 所有异常并返回结构化错误响应
5. **零 AI 幻觉：** 价格/新闻数据必须附原始链接，不可凭空生成
6. **协议铁律：** 3 个 MCP Server 必须使用 FastAPI + sse-starlette 实现 MCP over HTTP SSE
7. **Agent 铁律：** Client Agent 必须基于 LangGraph StateGraph，非简单脚本
8. **触发铁律：** 由 CLI 自然语言指令触发，禁止定时任务

---

*规划版本: v1.1 | 创建日期: 2026-06-09 | 最后修订: 2026-06-09 | 状态: 待评审*
