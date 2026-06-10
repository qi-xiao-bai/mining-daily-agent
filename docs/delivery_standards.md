# Delivery Standards — 交付物与产出效果红线

> 本文档是 CLAUDE.md 的子文档，定义面试级交付的硬性验收标准。
> 任何一项不达标，项目不予交付。

---

## 一、架构隔离红线

| 组件 | 职责 | 隔离要求 |
|------|------|----------|
| MCP Server: 新闻 | 矿权新闻采集、摘要提取 | 独立进程、独立端口、独立 Dockerfile |
| MCP Server: PDF | 矿权报告 PDF 解析、储量数据提取 | 独立进程、独立端口、独立 Dockerfile |
| MCP Server: 价格 | 矿产品价格数据采集、趋势计算 | 独立进程、独立端口、独立 Dockerfile |
| Client Agent | LangGraph 驱动，统筹调用 3 个 MCP Server，生成简报 | 独立进程，通过 MCP 协议与 Server 通信 |

**强制要求：**
- 3 个 MCP Server 之间禁止直接通信，所有数据流经由 Client Agent 协调
- 每个 MCP Server 必须有独立的 `pyproject.toml` / 依赖声明
- MCP 协议采用 stdio 传输，通过 `mcp-config.json` 统一注册
- **PDF Server 采用双引擎策略**：pymupdf（底座，纯文本/图像提取）+ pdfplumber（表格结构识别）。当 pymupdf 文本结构混乱时（典型：NI 43-101 报告的 Indicated/Inferred 储量跨页表格），自动切换 pdfplumber 提取结构化数据
- **Price Server 采用双数据源策略**：yfinance（Plan A，美股/主流外汇）+ akshare（Plan B，国内期货 SHFE/大宗商品/LME）。当 yfinance 无对应 ticker 时，自动切换 akshare 补充
- **大模型交互严格遵循应用层集成协议**：直接通过标准 API 网关或路由分发（如 9Router/Hermes/OpenClaw 端点），通过 `LLM_BASE_URL` + `LLM_API_KEY` 配置即可。**严禁在项目中编写任何针对底层模型的二开、侵入式定制或私有协议适配器代码**——这是纯时间浪费

---

## 二、输出效果红线

Agent Client 最终输出必须是一份**自包含的 Markdown 简报**，包含以下 5 个必选板块：

| 板块 | 内容 | 硬性要求 |
|------|------|----------|
| 新闻摘要 | 当日矿权领域重要新闻 3-5 条 | 每条必须附带原文链接 |
| 储量数据 | 关键矿产储量/产量数据 | 必须标注数据来源与时效 |
| 价格走势 | 主要矿产品价格及趋势 | 必须包含日期、价格数值、涨跌幅 |
| 风险提示 | 政策风险、市场风险、合规风险 | 必须有依据，禁止空洞警示 |
| 引用源链接 | 所有数据/新闻的原始出处 | 每一条引用必须可点击、可验证 |

**格式规范：**
- Markdown 格式，UTF-8 编码
- 文件命名：`矿权日报_YYYY-MM-DD.md`
- 禁止包含无法渲染的私有语法

---

## 三、交付体验红线

| 交付物 | 验收标准 |
|--------|----------|
| `mcp-config.json` | 完整配置 3 个 MCP Server 的连接信息，Client Agent 可直接读取启动。**`command` 字段必须动态适配运行环境**：Docker 中使用 `python`（由 Dockerfile 保证 PATH），本地开发使用虚拟环境的绝对路径或 `conda run -n langchain_v1_env python`。**禁止写死全局 `python` 导致依赖找不到** |
| `docker-compose.yml` | 一条 `docker-compose up` 命令在 **5 分钟内** 启动全部 4 个服务 |
| `README.md` | 包含：项目简介、架构图、一键启动步骤、环境变量说明 |
| `.env.example` | 所有必需环境变量的模板，无遗漏 |

**一键启动验收流程：**
1. `cp .env.example .env` 填入必要配置
2. `docker-compose up` 启动
3. 5 分钟内 Client Agent 输出首份 Markdown 简报
4. 简报内容满足上述 5 板块要求

---

## 四、代码质量红线

| 指标 | 标准 |
|------|------|
| 测试覆盖 | 核心逻辑（数据采集、解析、生成）覆盖率 ≥ 80% |
| Lint | 零 error，warning ≤ 5 |
| Type Check | `mypy --strict` 零 error |
| 安全扫描 | 无硬编码密钥、无敏感信息泄露 |

---

## 五、面试加分项（非硬性，但强烈建议）

- MCP Server 支持优雅降级（某个数据源不可用时，简报标注"数据暂缺"而非崩溃）
- Client Agent 支持自然语言指令（如"只看锂矿"过滤特定矿种）
- 简报支持 HTML/PDF 双格式输出
- 部署支持环境变量配置，无需修改代码即可切换数据源
