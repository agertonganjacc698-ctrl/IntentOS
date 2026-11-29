<div align="center">

# IntentOS

**The Source-Grounded Intent & Change-Control Layer for AI Coding Agents.**

**让 AI Coding Agent 真正听懂你的口语需求——改口不跑偏，换会话不失忆。**

[![Release](https://img.shields.io/github/v/release/agertonganjacc698-ctrl/IntentOS?label=Release&color=2563eb)](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v0.1.0)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776ab?logo=python&logoColor=white)](pyproject.toml)
[![MCP](https://img.shields.io/badge/Protocol-MCP%20%7C%20Skill%20%7C%20HTTP-0f766e)](integrations/mcp/README.md)
[![Local-First](https://img.shields.io/badge/Storage-Local%20SQLite-475569)](#设计原则与适用边界)

[下载 v0.1.0](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v0.1.0) · [为什么是 IntentOS](#为什么选择-intentos) · [能力导图](#核心能力全景) · [工作机制](#工作机制与真实案例) · [快速接入](#快速开始) · [MCP 工具](#mcp-工具一览)

</div>

<br />

![IntentOS Workflow](integrations/mcp/assets/how-intentos-works.webp)

---

## 为什么选择 IntentOS？

AI Coding Agent 写代码返工，大多数时候不是模型能力不够，而是**口语需求在多轮对话与跨会话切换中不断失真**。IntentOS 挂在你现有的 Codex、Claude Code、Cursor、DSH 或自研 Agent 之前，充当轻量、本地优先的**意图转译与需求基线控制层**：

| 真实开发场景 | 直接对话 / 静态提示词 (`AGENTS.md`) | 接入 IntentOS 后 |
| --- | --- | --- |
| 一句话混杂“现在做 + 随口问 + 以后做 + 别动某处” | 容易擅自实现临时想法，或顺手破坏禁区 | 自动拆解为 **Now / Boundary / Pending / Later**，逐条绑定原话切片 |
| 参数或指代不清（如“改成 20”） | 凭猜测直接改代码，改错后返工回滚 | 识别影响交付的关键歧义，**先抛出 1 个精准澄清问题**再执行 |
| 开发中途改主意、砍功能、调优先级 | 旧需求残留在上下文窗口里，Agent 反复按旧标准改 | SQLite 事务内原子升级基线（`v1 → v2`），逐项标明 `continue / modify / stop` |
| 换一个 Agent 或新开会话接力 | 重新铺垫背景，容易遗漏边界限制与已完成项 | 凭 `project_id` 读取 `project_handoff`，只交付**当前待办 + 有效限制 + 最新验收** |
| 旧版本修改迟到提交 | 容易误将旧交付当成新需求验收通过 | 按原始版本号留存事实与证据，**绝不污染或冒充新版验收通过** |
| 权限与生态锁定 | 许多框架要求替换整套 Agent 或接管终端 | 标准 `stdio` MCP + Agent Skill + HTTP，**不接管任何文件或命令执行权限** |

---

## 核心能力全景

```mermaid
mindmap
  root((IntentOS))
    语义转译
      原话切片追溯
      四象限边界拆解
      关键歧义拦截
    智能路由 dispatch
      direct 零开销放行
      translate 结构化交接
      ask 精准单问澄清
    项目基线控制
      原子版本升级
      任务影响分类
      跨会话统一 handoff
    验收与交付留痕
      事前验收标准
      三态证据 true · false · null
      旧版迟交隔离
    开放接入
      stdio MCP Server
      Agent Skill
      CLI 与 HTTP OpenAPI
```

---

## 工作机制与真实案例

### 1. 口语拆解：让每一条任务与边界可追溯到原话

> 「先给书单添加搜索框，别动现有布局。封面要不要换？分享按钮以后再做。」

![Intent Decomposition](docs/images/intent-explained.webp)

| 归类 | 结构化条目 | 行动边界 | 原话出处 |
| --- | --- | --- | --- |
| **Now** | 给书单添加搜索框 | 本轮直接执行 | `U1.1` |
| **Boundary** | 保持现有布局不变 | 硬性约束，禁止越界修改 | `U1.2` |
| **Pending** | 是否更换封面 | 挂起待用户拍板，禁止擅自开工 | `U1.3` |
| **Later** | 分享按钮 | 延期登记，本轮不实现 | `U1.4` |

### 2. 智能三路路由（`dispatch`）

| Route | 触发条件 | 系统动作 |
| --- | --- | --- |
| `direct` | 对象、动作与前文均明确（如已知列表高度后说“改成 160”） | 原样交接，零额外转译开销 |
| `translate` | 混杂临时想法、限制条件、对象比较或反馈纠错 | 转译为带原话出处与边界的结构化任务包 |
| `ask` | 存在会改变交付方向或权限边界的关键歧义 | 拦截执行，返回 1 个精准澄清问题 |

### 3. 原子化项目变更与验收留痕

当你在项目推进到一半时改口——例如「搜索先放一放，这版先按作者分组」——IntentOS 通过原子事务保证**意图、任务状态与验收标准始终处于同一版本**：

```mermaid
flowchart LR
    U["用户新消息 / 改口"] --> P["project_prepare<br/>只读影响分析"]
    P --> D{"存在关键歧义？"}
    D -- "是" --> A["向用户精准澄清"]
    A --> P
    D -- "否 · 已确认" --> C["project_change<br/>事务内原子推进"]
    C --> V["新基线 v2<br/>continue · modify · stop"]
    V --> H["project_handoff<br/>仅暴露当前待办与最新验收"]
    H --> E["宿主 Agent 执行"]
    E --> R["project_delivery<br/>按原版本号登记证据"]
```

- 每次变更必须对所有现有任务显式归类：`continue`（继续）、`modify`（修改并更新验收）或 `stop`（停止）。
- 交付结果严格区分 `passed: true`（已验证通过）、`false`（未通过）与 `null`（尚未验证），杜绝用口头自述替代真实证据。

---

## 系统交互架构

```mermaid
sequenceDiagram
    actor User as 用户
    participant Host as 宿主 Coding Agent
    participant OS as IntentOS (MCP / HTTP)

    User->>Host: 自然语言提需求 / 临时改口
    Host->>OS: dispatch / project_prepare (原话 + 必要前文)
    alt 清晰明确 (direct)
        OS-->>Host: 直接放行交接包
    else 存在关键歧义 (ask)
        OS-->>Host: 返回单个澄清问题
        Host->>User: 确认关键分歧
        User-->>Host: 补充回答
        Host->>OS: 提交已确认的变更与任务影响
    else 需要转译 (translate)
        OS-->>Host: 原话可追溯任务包 + 行动边界 + 验收标准
    end
    Note over Host: 宿主使用自有工具与权限读写代码、跑测试
    Host->>OS: project_delivery (按原版本号登记工作与逐项证据)
```

---

## 快速开始

### 方式一：MCP 接入现有 Agent（推荐）

适用于 Codex、Claude Code、Cursor、DSH 及任何支持本地 `stdio` MCP 的客户端。

**1. 安装 `intentos-mcp`**（需提前安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)）

下载并解压 [IntentOS-MCP-0.1.0.zip](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v0.1.0/IntentOS-MCP-0.1.0.zip)，在解压目录运行：

```sh
uv tool install --python 3.12 ./intentos_mcp-0.1.0-py3-none-any.whl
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

> 支持 Agent Skills 的宿主可一并加载包内 `skills/intentos/SKILL.md`，帮助 Agent 自动把握路由、基线变更与验收登记时机。

**3. 开新会话验证**

> 请用 IntentOS 整理这条需求，先给我任务清单，别动代码。先给书单添加搜索框。封面要不要换？分享按钮以后再做。

---

### 方式二：源码运行 CLI

需要 **Python 3.11+** 与 **uv**：

```sh
uv sync --frozen

# 智能三路路由
uv run intentos dispatch '改成 160' \
  --history '动态记录改成 162' \
  --context '上次改的是动态记录列表的高度。' \
  --engine local --json

# 捕获并转译口语需求（保存到本地 SQLite）
uv run intentos translate '先给书单添加搜索框。封面要不要换？分享按钮以后再做。别动代码。' \
  --contains '搜索框'

# 查看意图、导出交接包、版本对比与文本核对（将 ID 替换为返回编号）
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
uv run intentos translate '先把进度看板做清楚，别动现有布局。' --engine model
```

或复用本机已登录的 Codex CLI：

```sh
INTENTOS_MODEL_PROVIDER=codex INTENTOS_MODEL="your-codex-model" \
uv run intentos translate '先帮我看看报名进度，要不要加提醒以后再说。' --engine model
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
| `project_handoff` | Read-only | 仅返回当前待办任务、原话出处、有效边界、最新验收标准与已完成事实 |
| `project_version` | Read-only | 查看项目最新版或任意历史版本号（`revision`）的完整快照 |
| `project_delivery` | Write | 按原版本号记录实际交付工作与逐项验收证据（`true` / `false` / `null`） |
| `project_deliveries` | Read-only | 查询全部交付与证据历史（包含旧版本的迟到交付记录） |

---

## 设计原则与适用边界

- **Local-first**：所有意图、版本快照与验收证据均保存在本机 SQLite（MCP 默认 `~/.intentos/mcp.sqlite3`，CLI 默认 `.intentos/workspace.sqlite3`），无云端依赖。
- **Zero Execution Authority**：IntentOS 不读写你的业务代码、不执行 Shell 命令、不替代宿主权限体系；所有执行与最终语义确认始终由宿主 Agent 与用户掌握。
- **No Silent Baseline Drift**：未经用户确认的临时念头不会自动改写项目基线；缺少客观依据的验收项必须标为 `null`，绝不自动标绿。
