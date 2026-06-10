# CLAUDE.md — 矿权日报 Agent 最高宪法

## 终极目标
构建一个自动化 Agent，每日生成矿权领域 Markdown 简报，涵盖：
新闻摘要 | 储量数据 | 价格走势 | 风险提示 | 引用源链接

## 架构铁律
- 3 个 MCP Server（新闻/PDF/价格）物理隔离，1 个 Client Agent 统筹调用
- PDF Server：pymupdf（底座）+ pdfplumber（表格结构），自动切换
- Price Server：yfinance（Plan A）+ akshare（Plan B），自动切换
- 最终输出为一份自包含的 Markdown 简报
- `docker-compose up` 一条命令 5 分钟内启动全部服务
- 必须包含完整 `mcp-config.json`

## 技能生态地图
| 系列 | 技能 | 用途 |
|------|------|------|
| S | Superpowers 全生命周期 | brainstorming→writing-plans→subagent-dev→tdd→verification |
| P/G | context7 | 拉取 MCP/LangGraph 最新 API 文档 |
| P/G | mempalace + understand | 架构变动时持久记忆与图谱更新 |
| P/G | karpathy-guidelines | 杜绝过度设计 |
| P/G | ai-slop-cleaner | 阶段性清除 AI 冗余代码/注释 |
| P/G | code-review | 合并前质量审查 |
| P/G | diagnose + tdd | 报错时规范化诊断循环 |
| P/G | hookify + git-guardrails | 危险操作拦截 |

## 硬性铁律
1. 提交前必须跑通本地验证，红灯绝不提交
2. 严禁私自升级版本、引入未声明依赖、使用废弃 API
3. 遇报错禁止盲目重试，必须走 diagnose→tdd 循环
4. 文档与现实冲突时，立即停编码、先改文档
5. 编码前先查 context7 获取最新 API，禁止凭记忆写 API
6. 阶段完成必须过 ai-slop-cleaner + code-review
7. 路径禁止硬编码 Windows 盘符，必须适配 WSL/Docker/本地三环境
8. 大模型交互走标准 API 网关，禁止写底层模型适配器

## 子文档索引
- 技能触发地图 → `docs/skills_workflow.md`
- 交付验收红线 → `docs/delivery_standards.md`
- 技术栈版本死锁 → `docs/tech_stack.md`
- 统一 pip 依赖 → `requirements.txt`
