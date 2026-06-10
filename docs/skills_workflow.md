# Skills Workflow — 全量提效技能库强制触发地图

> 本文档是 CLAUDE.md 的子文档，定义所有 P/S/G 系列技能的强制触发时机与执行规范。
> 任何开发回合中，你必须主动调用以下技能，不得遗漏。

---

## 一、全生命周期工作流（S 系列 — Superpowers）

严格按以下顺序执行，不可跳步、不可逆序：

| 阶段 | 技能 | 触发时机 | 产出 |
|------|------|----------|------|
| 1. 需求澄清 | `brainstorming` | 接到新需求的第一时刻 | 需求澄清记录，明确范围与边界 |
| 2. 任务拆解 | `writing-plans` | 需求澄清完成后 | 分阶段任务清单，含依赖关系 |
| 3. 独立开发 | `subagent-driven-development` | 任务拆解完成后 | 各子任务并行开发，agent 隔离 |
| 4. 测试驱动 | `test-driven-development` | 编码前/编码中 | 先写测试，再写实现 |
| 5. 强制验证 | `verification-before-completion` | 每个任务标记完成前 | 全量测试通过 + 人工验收点 |

**强制规则：** 任何阶段产出不达标，回退到上一阶段，不得继续推进。

---

## 二、知识同步与记忆（P 系列 & G 系列）

| 技能 | 触发时机 | 执行规范 |
|------|----------|----------|
| `context7` | 编写涉及 MCP SDK 或 LangGraph 的新代码**之前** | 拉取最新 API 文档，对比变更日志，确认 API 签名未变。禁止凭缓存记忆直接编码。 |
| `mempalace` | 项目产生重要架构变动（新增/删除服务、调整数据流、修改接口契约） | 将架构决策、关键权衡写入持久记忆，确保跨会话可追溯。 |
| `understand` | 架构变动后同步 `mempalace` | 更新项目架构图谱，保持文档与代码的一致性。 |

**强制规则：** 未查 context7 就写框架代码 = 违宪。架构变动不记录 = 违宪。

---

## 三、代码质量与重构（P 系列 & G 系列）

| 技能 | 触发时机 | 执行规范 |
|------|----------|----------|
| `karpathy-guidelines` | 全程编码过程 | 杜绝过度设计：不超过 3 层抽象、不预埋未使用扩展点、函数不超过 50 行。简单优于聪明。 |
| `ai-slop-cleaner` | 每个阶段性功能完成后（合并前） | 扫描并清除：冗余注释、过度封装、无用 import、AI 味道的废话文档。代码应如优秀工程师手写。 |
| `code-review` | 代码合并/提交前 | 逐项审查：命名规范、错误处理、安全漏洞、性能隐患、测试覆盖。不通过则打回。 |

**强制规则：** 合并代码未过 `ai-slop-cleaner` + `code-review` = 违宪。

---

## 四、防错与安全护栏（P 系列 & G 系列）

| 技能 | 触发时机 | 执行规范 |
|------|----------|----------|
| `diagnose` | 遇到任何报错/异常的第一时刻 | **绝对禁止盲目重试！** 必须走诊断循环：复现→定位根因→制定修复方案→验证修复。 |
| `tdd` | `diagnose` 定位根因后 | 先写失败测试覆盖 bug，再修复实现，确保回归防护。 |
| `hookify` | 项目初始化阶段 | 配置 git hooks：pre-commit 跑 lint + type-check，pre-push 跑全量测试。 |
| `git-guardrails` | 项目初始化阶段 | 拦截危险操作：force push、直接推 main、提交敏感信息（密钥/token）。 |

**强制规则：** 遇错不 diagnose 就盲试 = 违宪。项目无 hookify/guardrails = 违宪。

---

## 技能触发速查流程

```
新需求 → brainstorming → writing-plans → [编码前 context7] → subagent-dev
  ↓ (每段编码)                      ↓ (遇错)           ↓ (阶段完成)
karpathy-guidelines            diagnose → tdd      ai-slop-cleaner
  ↓                                                    ↓
                                                   code-review
  ↓ (架构变动)                                        ↓
mempalace + understand                         verification → 完成
```
