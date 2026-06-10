# Tech Stack — 技术栈与版本死锁清单

> 本文档是 CLAUDE.md 的子文档，锁定所有框架与依赖版本。
> **严禁私自升级版本、引入未声明依赖、使用被废弃的 API。**
> 如需变更，必须先更新本文档，再执行代码修改。
> 统一 pip 安装文件：项目根目录 `requirements.txt`

---

## 运行环境

| 项目 | 版本锁定 | 来源 |
|------|----------|------|
| Python | **3.12.12** | Conda 环境 `langchain_v1_env` |
| Conda | 当前已安装版本 | 环境管理 |

> 🚨 **跨平台路径约束（WSL/Docker/本地开发）**：
> - **禁止硬编码 Windows 盘符路径**（如 `E:\Python\...`）出现在任何脚本、配置或代码中
> - **本地开发**：使用 `conda run -n langchain_v1_env python` 或项目级 `venv/bin/python`
> - **Docker 容器内**：使用容器内相对路径 `/app/venv/bin/python` 或直接 `python`（由 Dockerfile 确保 PATH）
> - **mcp-config.json 的 command 字段**：必须通过环境变量或启动脚本动态适配，禁止写死绝对路径
> - **参考映射**：Windows `E:\Python\conda_envs\langchain_v1_env` ≈ WSL `/mnt/e/Python/conda_envs/langchain_v1_env` ≈ Docker `/app/venv`

---

## 核心框架（从环境继承 — 已安装）

| 包名 | 锁定版本 | 用途 | 约束 |
|------|----------|------|------|
| `langchain` | **1.2.6** | LangChain 框架主体 | 不引入 langchain 全家桶外的新子包 |
| `langchain-core` | **1.2.7** | LangChain 核心抽象 | 所有 Chain/Tool 基于 core 开发 |
| `langchain-openai` | **1.1.7** | OpenAI/兼容 LLM 接入 | LLM 调用唯一入口 |
| `langgraph` | **1.0.6** | Agent 状态图编排 | 编码前必须用 context7 拉取最新 API |
| `openai` | **2.15.0** | OpenAI Python SDK | 不得绕过此 SDK 直接调 HTTP |

---

## 新增核心依赖（需 pip install — 锁定版本）

| 包名 | 锁定版本 | 用途 | 备注 |
|------|----------|------|------|
| `mcp` | **1.27.2** | MCP SDK，构建 3 个 Server + Client | 编码前必须用 context7 拉取最新 API |

---

## MCP Server 共享依赖（从环境继承 — 已安装）

| 包名 | 锁定版本 | 用途 |
|------|----------|------|
| `pydantic` | **2.12.5** | 数据模型校验 |
| `httpx` | **0.28.1** | 异步 HTTP 客户端 |
| `tenacity` | **9.1.2** | 重试/熔断 |
| `orjson` | **3.11.5** | 高性能 JSON 序列化 |
| `loguru` | **0.7.3** | 结构化日志 |
| `PyYAML` | **6.0.3** | YAML 配置解析 |

## MCP Server 共享依赖（新增 — 需 pip install）

| 包名 | 锁定版本 | 用途 |
|------|----------|------|
| `aiofiles` | **25.1.0** | 异步文件操作 |

---

### 新闻 MCP Server 专属（新增 — 需 pip install）

| 包名 | 锁定版本 | 用途 |
|------|----------|------|
| `feedparser` | **6.0.12** | RSS/Atom 订阅解析 |
| `beautifulsoup4` | **4.15.0** | HTML 内容提取 |
| `lxml` | **6.1.1** | BS4 解析器后端 |
| `trafilatura` | **2.1.0** | 文章正文提取（替代 newspaper3k） |

### PDF MCP Server 专属（新增 — 需 pip install）

| 包名 | 锁定版本 | 用途 |
|------|----------|------|
| `pymupdf` | **1.27.2** | PDF 文本提取（底座：速度快，覆盖广） |
| `pdfplumber` | **0.11.4** | PDF 表格结构识别（专攻跨页/复杂表格） |

> 🏗️ **双引擎策略**：pymupdf 负责纯文本/图像提取（速度快），pdfplumber 负责表格框线识别（结构准）。
> 当 pymupdf 抓取的文本结构混乱时（典型场景：NI 43-101 报告的 Indicated/Inferred 储量表格），
> 自动切换 pdfplumber 提取结构化数据后再喂给大模型，避免幻觉。
>
> ⚠️ 移除 camelot-py：依赖系统级 Ghostscript，Windows/Docker 环境兼容性差。

### 价格 MCP Server 专属（新增 — 需 pip install）

| 包名 | 锁定版本 | 用途 |
|------|----------|------|
| `pandas` | **3.0.3** | 价格数据时序处理 |
| `yfinance` | **1.4.1** | Plan A：美股/主流外汇/部分期货 |
| `akshare` | **1.18.64** | Plan B：国内期货（SHFE）/大宗商品/LME |

> 🏗️ **双数据源策略**：yfinance 为 Plan A（覆盖美股/主流外汇），
> 当 yfinance 找不到 ticker（典型场景：上期所锂期货、上海钢联铁矿石、LME 小众品种）时，
> 自动切换 akshare 作为 Plan B 补充。akshare 是目前开源界对国内期货支持最全的库。

---

## Client Agent 依赖（从环境继承 — 已安装）

| 包名 | 锁定版本 | 用途 |
|------|----------|------|
| `langsmith` | **0.6.4** | LangSmith 追踪（可选） |
| `tiktoken` | **0.12.0** | Token 计数 |
| `tavily-python` | **0.7.19** | Tavily 搜索（备选数据源） |

## Client Agent 依赖（新增 — 需 pip install）

| 包名 | 锁定版本 | 用途 |
|------|----------|------|
| `jinja2` | **3.1.6** | Markdown 简报模板渲染 |

---

## 基础设施/服务框架（从环境继承 — 已安装）

| 包名 | 锁定版本 | 用途 |
|------|----------|------|
| `fastapi` | **0.136.3** | MCP Server HTTP 传输层 |
| `uvicorn` | **0.40.0** | ASGI 服务器 |
| `starlette` | **0.52.1** | FastAPI 底层框架 |
| `sse-starlette` | **2.1.3** | SSE 流式响应 |
| `SQLAlchemy` | **2.0.46** | Checkpoint 持久化（可选） |
| `aiosqlite` | **0.22.1** | 异步 SQLite |
| `langgraph-checkpoint` | **4.1.1** | LangGraph 检查点 |
| `langgraph-checkpoint-sqlite` | **3.1.0** | SQLite 检查点存储 |
| `langgraph-prebuilt` | **1.0.6** | LangGraph 预构建节点 |
| `langgraph-sdk` | **0.3.3** | LangGraph SDK |
| `python-dotenv` | **1.2.1** | .env 环境变量加载 |
| `tabulate` | **0.9.0** | 表格格式化输出 |
| `tqdm` | **4.67.1** | 进度条 |

---

## 开发与质量工具（新增 — 需 pip install）

| 包名 | 锁定版本 | 用途 |
|------|----------|------|
| `pytest` | **9.0.3** | 测试框架 |
| `pytest-asyncio` | **1.4.0** | 异步测试支持 |
| `pytest-cov` | **7.1.0** | 测试覆盖率 |
| `mypy` | **2.1.0** | 静态类型检查 |
| `ruff` | **0.15.16** | Linter + Formatter |
| `pre-commit` | **4.6.0** | Git hooks 管理 |

---

## Docker 基础设施

| 项目 | 版本 | 用途 |
|------|------|------|
| Docker | ≥ 24.0 | 容器化部署 |
| Docker Compose | ≥ 2.27 (V2) | 多服务编排 |
| Python 基础镜像 | `python:3.12-slim` | 所有容器统一基础镜像 |

---

## 环境变量（.env 模板）

```env
# LLM 配置
LLM_API_KEY=sk-xxx
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o

# 数据源配置（按需填写）
NEWS_RSS_FEEDS=
PDF_SOURCE_URL=
PRICE_API_KEY=

# 价格数据源切换（yfinance 为主，akshare 为备）
# 当 yfinance 无对应 ticker 时，自动启用 akshare
# AKSHARE_RATE_LIMIT=1  # akshare 请求间隔秒数（防反爬，默认1）
```

---

## 版本变更流程

1. 发现需要新增/升级依赖 → 更新本文档 + `requirements.txt`
2. 在 Conda 环境中 `pip install -r requirements.txt` 验证
3. 运行全量测试验证兼容性
4. 提交变更，commit message 标注 `chore: deps update`
