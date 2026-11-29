<div align="center">

# IntentOS

**The Source-Grounded Intent & Granularity Alignment Layer for AI Coding Agents.**

**用大白话直接跟 AI 聊，让 AI 自己对齐工程颗粒度——不脑补加戏、红线不越界、改口不跑偏、换会话不失忆。**

[![Release](https://img.shields.io/github/v/release/agertonganjacc698-ctrl/IntentOS?label=Release&color=2563eb)](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v0.2.0)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776ab?logo=python&logoColor=white)](pyproject.toml)
[![MCP](https://img.shields.io/badge/Protocol-MCP%20%7C%20Skill%20%7C%20HTTP-0f766e)](integrations/mcp/README.md)
[![Local-First](https://img.shields.io/badge/Storage-Local%20SQLite-475569)](#设计原则与适用边界)

[下载 v0.2.0](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v0.2.0) · [为什么是 IntentOS](#为什么选择-intentos) · [能力导图](#核心能力全景) · [实战案例](#实战案例三轮真实迭代看懂-intentos) · [快速接入](#快速开始) · [MCP 工具](#mcp-工具一览)

</div>

<br />

![IntentOS Workflow](integrations/mcp/assets/workflow-v2.webp)

---

## 为什么选择 IntentOS？

AI Coding Agent 写代码返工，大多数时候不是模型不够强，而是**人的大白话与 AI 执行所需的工程颗粒度没对齐**——且在多轮对话与跨会话切换中不断失真。

不同于普通的“提示词扩写 / 润色工具”（容易替你脑补加戏、越界改代码），IntentOS 挂在 Codex、Claude Code、Cursor、DSH 或自研 Agent 之前，让 AI 在自然语言对话中**按协议自己对齐颗粒度：有原话溯源、有行动红线、缺信息先反问、改需求就原子更新基线**：

| 真实开发场景 | 直接对话 / 普通提示词扩写 / `AGENTS.md` | 接入 IntentOS 后 |
| --- | --- | --- |
| 空泛/许愿式需求（如“做个前端/类似小红书”“接个支付”“优化性能”“把页面弄高级点”） | AI 随手糊单文件 HTML、盲猜技术栈，或脑补出庞大烂尾半成品 | **通用清晰度门禁 + 四维对齐协议**：拦住盲目开工，用大白话确认工程级别、关键方案与首版不做清单，附默认工程推荐 |
| 主任务夹带“顺便优化 / 顺手重构”或直接甩报错“修复它” | AI 借机大改十几个无关文件（代码漂移），或用空 `try/catch` / `@ts-ignore` 假修复敷衍 | **自动隔离“顺便项”为待讨论**；报错修复自动注入**找根因、禁吞错/特例敷衍、必验证**护栏；高破坏半径操作先出计划再动 |
| 用大白话提模糊需求，想让 AI 自己理清颗粒度 | 提示词扩写容易“自作聪明加戏”，把没要求的功能一并改了 | **对齐但不脑补**：让 AI 按协议拆清颗粒度，每条回指原话切片，绝不擅自扩写 |
| 一句话混杂“现在做 + 红线别动 + 随口问 + 以后做” | 容易顺手重构禁区代码，或擅自实现临时想法 | 自动拆解为 **Now / Boundary / Pending / Later**，逐条绑定原话切片 |
| 参数或指代不清（如“改成 60”） | 凭猜测直接改代码，改错后返工回滚 | 识别影响交付的关键歧义，**先抛出 1 个精准澄清问题**再动手 |
| 开发中途改主意、砍方案、调优先级 | 旧需求残留在上下文窗口里，Agent 反复按旧标准改 | SQLite 事务内原子升级基线（`v1 → v2`），逐项标明 `continue / modify / stop` |
| 换一个 Agent 或新开会话接力 | 重新铺垫背景，容易遗漏前期红线与已完成项 | 凭 `project_id` 读取 `project_handoff`，只交付**当前待办 + 有效红线 + 最新验收** |
| 旧版本代码迟到提交 | 容易误将旧交付当成新需求验收通过 | 按原始版本号留存事实与证据，**绝不污染或冒充新版验收通过** |
| 权限与生态锁定 | 许多框架要求替换整套 Agent 或接管终端 | 标准 `stdio` MCP + Agent Skill + HTTP，**不接管任何文件或命令执行权限** |

---

## 核心能力全景

![核心能力全景](docs/images/capability-mindmap-v2.webp)

---

## 实战案例：三轮真实迭代看懂 IntentOS

> 场景：你正在给线上服务的导出接口 `/api/export` 做限流与配额改造。

### Round 1 · 口语拆解：把「行动、红线、纠结、延期」一次分清

你随口对 Agent 说了一句话：

> 「先把 `/api/export` 加上每分钟限流，别动现有的登录鉴权逻辑。要不要顺便把错误码统一重构一下？Redis 集群支持下个版本再做。」

- **直接发给普通 Agent**：很容易一上头顺手改了鉴权中间件，甚至把全项目错误码一起重构，最后 PR 炸出十几个无关文件。
- **IntentOS 真实转译结果**（本地离线引擎即可复现，每条绑定原话编号）：

```text
v1  任务交接
  U1.1  当前优先项 · 先把 /api/export 加上每分钟限流
  U1.2  限制       · 别动现有的登录鉴权逻辑
  U1.3  待讨论     · 要不要顺便把错误码统一重构一下
  U1.4  延期项     · Redis 集群支持下个版本再做
```

![Intent Decomposition](docs/images/intent-decomposition-v2.webp)

| 归类 | 结构化条目 | 给宿主 Agent 的行动边界 | 原话出处 |
| --- | --- | --- | --- |
| **Now** | 给 `/api/export` 增加每分钟限流 | 本轮立即执行 | `U1.1` |
| **Boundary** | 保持现有登录鉴权逻辑不变 | 硬性红线，禁止越界修改 | `U1.2` |
| **Pending** | 是否统一重构错误码 | 挂起待用户拍板，禁止擅自开工 | `U1.3` |
| **Later** | Redis 集群支持 | 记入后续版本，本轮不实现 | `U1.4` |

### Round 2 · 智能路由（`dispatch`）：有歧义就拦住，够明确就直通

接着你发了一句极短的修改指令：**「改成 60」**。

| 当前上下文 | 路由判定 | 系统行为 |
| --- | --- | --- |
| 缺少唯一指代（如「改成 60」）或跨领域空泛许愿（如「做个前端」「接个支付」「优化性能」「修一下这个问题」） | `translate → ask` | **禁止直接放行**：进入四维颗粒度对齐层，结合当前领域返回 1 个非技术大白话问题与默认工程建议，确认后再动手 |
| 前文已明确上一轮在调 `/api/export` 每分钟最大请求数 | `direct` | **零开销直通**，连同必要前文直接交由宿主 Agent 修改 |
| 夹杂新限制、对象比较或“没生效”等纠错反馈 | `translate` | 进入转译层，生成带原话出处与核查要求的新任务包 |

### Round 3 · 中途改方案 & 跨会话接力：基线原子升级，旧交付绝不串台

做到一半你改变了方案：

> 「单机限流先停掉，这版直接做租户级配额；不动登录鉴权照旧。」

![项目变更流程](docs/images/change-workflow-v2.webp)

- **任务影响显式归类**：原单机限流任务 `rate-limit` 明确标为 `stop`，新增 `tenant-quota` 并绑定新验收标准（例如“不同租户配额互不影响、超额返回 HTTP 429”），既有红线 `U1.2` 自动延续到 `v2`。
- **换会话 / 换 Agent 不失忆**：新开一个 Codex 或 Claude Code 会话，调用 `project_handoff` 只获取 `v2` 当前待办、有效红线和验收标准，彻底告别长上下文污染。
- **迟到旧交付不冒充新版通过**：即便旧会话里还在执行的 `v1` 单机限流代码稍后提交，系统也仅按 `v1` 记为历史事实，绝不误判为 `v2` 通过；验收结果严格区分 `true`（实测通过）、`false`（未通过）与 `null`（尚未验证）。

---

## 系统交互架构

![系统交互架构](docs/images/interaction-sequence-v2.webp)

---

## 快速开始

### 方式一：MCP 接入现有 Agent（推荐）

适用于 Codex、Claude Code、Cursor、DSH 及任何支持本地 `stdio` MCP 的客户端。

**1. 安装 `intentos-mcp`**（需提前安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)）

下载并解压 [IntentOS-MCP-0.2.0.zip](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v0.2.0/IntentOS-MCP-0.2.0.zip)，在解压目录运行：

```sh
uv tool install --python 3.12 ./intentos_mcp-0.2.0-py3-none-any.whl
uv tool dir --bin
```

**2. 在 Agent 中注册 MCP 服务**

```json
{
  "mcpServers": {
    "intentos": {
      "command": "/absolute/path/to/intentos-mcp",
      "args": []
    }
  }
}
```

<details>
<summary>Codex CLI · DSH · 自定义数据库路径</summary>

**Codex CLI（macOS / Linux）：**

```sh
codex mcp add intentos -- "$(uv tool dir --bin)/intentos-mcp"
```

**DSH（不修改日常 profile）：**

```sh
PATH="$(uv tool dir --bin):$PATH" dsh --profile headless --patch ./dsh.patch.yml '请列出 IntentOS 可用的工具'
```

**按项目隔离 SQLite 存储（`INTENTOS_DB`）：**

```json
{
  "mcpServers": {
    "intentos": {
      "command": "/absolute/path/to/intentos-mcp",
      "args": [],
      "env": {
        "INTENTOS_DB": "/absolute/path/to/project.sqlite3"
      }
    }
  }
}
```

完整图文步骤与 Windows 配置见 [MCP 接入指南](integrations/mcp/README.md)。

</details>

> **让 AI 日常自动对齐颗粒度**：支持 Agent Skills 的宿主建议一并加载包内 `skills/intentos/SKILL.md`——之后你照常用自然语言跟 AI 正常聊天，它就会在动手改代码前**自动**先调用 IntentOS 对齐颗粒度、确认红线与更新基线，无需每次手动提醒。

**3. 开新会话验证**

> 请用 IntentOS 整理这条需求，先给我任务清单，别动代码。先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。要不要顺便把错误码统一重构一下？Redis 集群支持下个版本再做。

---

### 方式二：源码运行 CLI

需要 **Python 3.11+** 与 **uv**：

```sh
uv sync --frozen

# 1. 复现 Round 1：口语转译并保存到本地 SQLite
uv run intentos translate \
  '先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。要不要顺便把错误码统一重构一下？Redis 集群支持下个版本再做。' \
  --contains '限流'

# 2. 复现 Round 2：无上下文时触发澄清 (ask)，有明确前文时零开销直通 (direct)
uv run intentos dispatch '改成 60' --engine local --json
uv run intentos dispatch '改成 60' \
  --history '把 /api/export 限流阈值设成 100' \
  --context '上次改的是 /api/export 每分钟最大请求数。' \
  --engine local --json

# 3. 查看意图、导出任务交接包、对比版本与核对文本交付（将 ID 替换为第 1 步返回的编号）
uv run intentos show ID
uv run intentos handoff ID
uv run intentos diff ID
uv run intentos verify ID --revision 1 --file delivery.txt
```

<details>
<summary>接入自定义模型端点或本机 Codex CLI 引擎</summary>

默认使用内置本地规则引擎（离线可复现）。如需连接 OpenAI 兼容 `/chat/completions` 接口：

```sh
INTENTOS_BASE_URL="https://your-endpoint/v1" \
INTENTOS_MODEL="your-model" \
INTENTOS_API_KEY="your-key" \
uv run intentos translate '先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。' --engine model
```

或复用本机已登录的 Codex CLI：

```sh
INTENTOS_MODEL_PROVIDER=codex INTENTOS_MODEL="your-codex-model" \
uv run intentos translate '先把 /api/export 加上每分钟限流，Redis 集群以后再说。' --engine model
```

</details>

---

### 方式三：HTTP OpenAPI 服务

```sh
uv run intentos serve --port 8765
```

绑定本机回环地址，访问 `http://127.0.0.1:8765/docs` 即可在线调试完整 OpenAPI 接口（`/v1/dispatch`、`/v1/intents/*`、`/v1/projects/*`），根路径 `/` 提供服务自描述发现信息。

---

## MCP 工具一览

`intentos-mcp` 通过标准 `stdio` 暴露 8 个工具，宿主启动后通过 `tools/list` 自动发现完整 JSON Schema：

| Tool | Access | 说明 |
| --- | --- | --- |
| `dispatch` | Write | 单轮口语路由，返回 `ready`（直接交接）、`needs_reading`（宿主解读）或 `awaiting_user`（澄清问题） |
| `project_start` | Write | 将已确认意图、初始任务、原话出处与预先约定的验收条件登记为项目 `v1` |
| `project_prepare` | Read-only | 读取最新基线、用户原话与当前可见材料，生成变更影响分析输入 |
| `project_change` | Write | 原子提交版本升级，为每个现有任务标记 `continue / modify / stop` 并同步更新验收 |
| `project_handoff` | Read-only | 仅返回当前待办任务、原话出处、有效红线、最新验收标准与已完成事实 |
| `project_version` | Read-only | 查看项目最新版或任意历史版本号（`revision`）的完整快照 |
| `project_delivery` | Write | 按原版本号记录实际交付工作与逐项验收证据（`true` / `false` / `null`） |
| `project_deliveries` | Read-only | 查询全部交付与证据历史（包含旧版本的迟到交付记录） |

---

## 设计原则与适用边界

- **Local-first**：所有意图、版本快照与验收证据均保存在本机 SQLite（MCP 默认 `~/.intentos/mcp.sqlite3`，CLI 默认 `.intentos/workspace.sqlite3`），无云端依赖。
- **Zero Execution Authority**：IntentOS 不读写你的业务代码、不执行 Shell 命令、不替代宿主权限体系；所有执行与最终语义确认始终由宿主 Agent 与用户掌握。
- **No Silent Baseline Drift**：未经用户确认的临时念头不会自动改写项目基线；缺少客观依据的验收项必须标为 `null`，绝不自动标绿。
