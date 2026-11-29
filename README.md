<div align="center">

# IntentOS

**The Personal Intent, Engineering Guardrail & Context Layer for AI Coding Agents.**

**不必精通提示词或复杂技术栈——用自然语言直接与 AI 对话，自动对齐工程颗粒度、守住改动边界，并在使用中持续沉淀你的个人偏好。**

[![Release](https://img.shields.io/github/v/release/agertonganjacc698-ctrl/IntentOS?label=Release&color=2563eb)](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v0.3.0)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776ab?logo=python&logoColor=white)](pyproject.toml)
[![MCP](https://img.shields.io/badge/Protocol-MCP%20%7C%20Skill%20%7C%20HTTP-0f766e)](integrations/mcp/README.md)
[![Local-First](https://img.shields.io/badge/Storage-Local%20SQLite-475569)](#设计原则与适用边界)

[下载 v0.3.0](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v0.3.0) · [常见问题与对比](#常见问题与对比) · [个人框架与偏好进化](#个人框架与偏好进化v030) · [实战案例](#实战案例三轮完整迭代) · [快速开始](#快速开始) · [MCP 工具](#mcp-工具一览)

</div>

<br />

![IntentOS Workflow](integrations/mcp/assets/workflow-v2.webp)

---

## 概览

你照常在 **Codex、Claude Code、Cursor、DSH** 或自研 Agent 中用自然语言提需求，**IntentOS** 位于你和 Agent 之间，负责三件核心事项：

1. **需求颗粒度对齐**：将宽泛口语拆解为可追溯原话的任务与边界；存在关键歧义时用非技术语言先确认，避免交付形态降级（用一次性玩具实现敷衍正式工程）、把用户的举例写死成全部规则，或擅自扩写需求。
2. **工程护栏与上下文管理**：按小步节奏推进、锁死红线、隔离“顺便优化”带来的代码漂移、防止报错被敷衍掩盖；对话变长后可直接凭极简交接包开启干净新会话。
3. **个人框架与偏好进化（Looping）**：内置渐进式技术栈蓝图，并将经你确认的习惯与纠偏沉淀在本地——后续重复追问越来越少，跨不同 AI 工具无缝共享。

> **IntentOS 不替代现有 Agent，也不接管执行权。** 文件读写、代码修改与命令运行始终由你的宿主 Agent 在授权范围内完成；所有记录仅保存在本机 SQLite 数据库中。

---

## 常见问题与对比

无论初次使用 AI 搭建项目，还是在已有代码库中进行多轮迭代，高频问题高度一致：

| 开发场景 | 直接对话 / 普通提示词扩写 | 接入 IntentOS v0.3.0 后 |
| --- | --- | --- |
| **宽泛或对标式需求**：*“我要做一个前端 / 类似小红书 / 接个支付”* | 容易以一次性玩具实现敷衍，或盲猜技术栈产出难以运行的半成品 | **清晰度门禁 + 四维对齐**：用非技术语言确认原型或正式工程、首版不做清单，并给出渐进式默认方案 |
| **把用户的举例当成死规则**：*“保护好关键配置，比如别动 `.env`”* | AI 对单个例子过拟合，只守住 `.env` 却改坏其他同类配置，或把临时例子写死成永久口号 | **防案例过拟合护栏**：识别“比如/例如”等举例信号，自动要求提炼背后的一类通用原则而非照字面窄化范围 |
| **单句混杂多层意图**：*“先加 A，别动 B，顺便优化 C，D 以后做”* | 借“顺便优化”顺手修改十余个无关文件（代码漂移），破坏已有逻辑 | 拆分为 **Now / Boundary / Pending / Later**，**“顺便项”自动隔离为待确认**，逐条绑定原话编号 |
| **报错修复**：*“报错了 TypeError，修复它”* | 容易用空 `try/catch` 吞错、加 `@ts-ignore` 或硬编码特例敷衍，越改越乱 | 自动注入**反假修复护栏**：先复现定位根因、禁止吞错与特例敷衍、修复后须提供实测证据 |
| **高破坏半径操作**：*“跑数据库迁移 / 批量重构 / 直接上线”* | 终端型 Agent 直接改动本地库或关键配置，难以回滚 | **高影响确认门禁**：未明确确认方案前先拦截，输出影响范围与计划后再执行 |
| **长会话上下文腐烂与中途改需求** | 遗忘前期红线、新旧要求互相冲突，反复返工 | **原子基线（`v1 → v2`）+ 防腐烂交接**：新会话读取 `project_handoff`，只加载当前待办、有效红线与最新验收 |
| **切换 AI 工具后重新调教** | 单个工具的记忆无法跨宿主复用，且新旧偏好容易互相冲突 | **跨宿主偏好进化环**：从真实纠偏中提炼习惯、经确认生效、改口自动作废旧规，所有 MCP Agent 共享 |

---

## 核心能力全景

![核心能力全景](docs/images/capability-mindmap-v3.webp)

---

## 个人框架与偏好进化（v0.3.0）

![渐进式技术栈蓝图与偏好进化环](docs/images/blueprint-and-loop-v3.webp)

### 1. 渐进式技术栈蓝图

面对“不知道如何选技术栈”的痛点，既不能用难以扩展的一次性原型敷衍，也不应第一天就引入十几个云服务。IntentOS 内置 **3 套可选渐进式蓝图**（`indie_saas`、`web_app`、`local_service`），**不强制绑定，按阶段按需解锁**：

| 阶段 | 以 `indie_saas` 蓝图为例 | 适用时机 |
| --- | --- | --- |
| **Stage 0 · 起步 MVP** | **GitHub**（版本控制）· **Codex / Claude Code / Cursor**（编码）· **Vercel**（部署）· **Supabase**（后端 + PostgreSQL） | 首版先跑通 1 个核心闭环，避免过度设计 |
| **Stage 1 · 商业化必备** | **Clerk / Supabase Auth**（登录）· **Stripe**（支付）· **Resend**（邮件）· **Upstash Redis**（限流缓存）· **Namecheap + Cloudflare DNS**（域名解析） | 需要真实用户登录、收费或防刷时按需接入 |
| **Stage 2 · AI 检索与运维** | **Supabase `pgvector` → Pinecone**（向量库）· **PostHog**（数据分析）· **Sentry**（报错监控） | 有真实流量与线上反馈后再启用 |

你可以一键采纳其中一套作为默认框架，也可随时补充或替换成自己的技术栈（例如 `uv run intentos profile adopt indie_saas --notes "数据库用自托管 PostgreSQL"`）。

### 2. 跨 Agent 偏好进化环

为避免普通记忆系统将一次性特例静默固化、导致新旧规则冲突，IntentOS 的偏好进化遵循三条边界：

- **只从真实摩擦中提炼**：`profile_read(scan_candidates=True)` 扫描历史澄清（`answer`）、纠偏（`correct`）与高频红线，生成带原话出处的候选规则。
- **显式确认生效，改口自动覆盖旧规**：规则状态严格走 `proposed → active → superseded / revoked`，按 **全局（`global`）** 与 **单项目（`project:<id>`）** 隔离；切换方案时旧规则自动标为 `superseded`，避免新旧冲突。
- **自动注入后续交接，跨宿主共享**：生效偏好自动带入 `dispatch` 与 `project_handoff`——采纳蓝图或确认习惯后，后续同类需求不再重复追问，并在 Codex / Claude Code / Cursor / DSH 之间无缝共享。

### 3. 上下文防腐烂与按需审查库（`review_guide`）

- **干净会话续接（`context_hygiene`）**：`project_handoff` 是一份精炼的高信噪比交接快照；对话过长或切换阶段时，可直接新开会话拉取它，剔除过期对话干扰。
- **14 套按需审查方法（`review_guide`）**：包含 `engineering_hygiene`（小步垂直切片、Git 检查点、密钥隔离）、`requirements`、`alternatives`、`diagnosis`、`prototype`、`incremental`、`interaction` 等。简单任务零开销跳过，仅在存在影响结果的判断时按需读取，纯只读、不调模型、不写库。

---

## 实战案例：三轮完整迭代

> 场景：你正在给线上服务的导出接口 `/api/export` 做限流与配额改造。

### Round 1 · 口语拆解：把「行动、红线、纠结、延期」一次分清

你随口对 Agent 说了一句话：

> 「先把 `/api/export` 加上每分钟限流，别动现有的登录鉴权逻辑。要不要顺便把错误码统一重构一下？Redis 集群支持下个版本再做。」

- **直接发给普通 Agent**：很容易一上头顺手改了鉴权中间件，甚至把全项目错误码一起重构，PR 炸出十几个无关文件。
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

### Round 2 · 智能路由（`dispatch`）：模糊就对齐，明确就直通

| 当前输入与上下文 | 路由判定 | 系统行为 |
| --- | --- | --- |
| 空泛许愿（如「做个前端」「做个类似小红书的 App」「接个支付」「优化性能」）或缺少唯一对象（如「改成 60」） | `translate → ask` | **禁止盲目动手**：进入四维对齐层，用非技术大白话问出 1 个最关键问题并附默认工程建议 |
| 主任务夹带「顺便优化/重构」，或带报错日志要求「修复它」 | `translate` | 自动隔离“顺便项”防代码漂移；报错修复自动注入**找根因、禁吞错、必验证**护栏 |
| 前文已明确对象与参数（如已知调 `/api/export` 限流后说「改成 60」），或已采纳对应蓝图 | `direct` | **零开销直通**，连同必要前文与生效偏好直接交由宿主 Agent 执行 |

### Round 3 · 中途改方案 & 跨会话接力：基线原子升级，旧交付绝不串台

做到一半你改变了方案：

> 「单机限流先停掉，这版直接做租户级配额；不动登录鉴权照旧。」

![项目变更流程](docs/images/change-workflow-v2.webp)

- **任务状态显式归类**：原单机限流任务 `rate-limit` 明确标为 `stop`，新增 `tenant-quota` 并绑定新验收标准（例如“不同租户配额隔离、超额返回 HTTP 429”），既有红线 `U1.2` 自动延续到 `v2`。
- **换会话 / 换 Agent 不失忆**：新开一个 Codex 或 Claude Code 会话，调用 `project_handoff` 只获取 `v2` 当前待办、有效红线、生效个人偏好与验收标准。
- **迟到旧交付不冒充新版通过**：旧会话里未停下的 `v1` 代码即使稍后提交，也仅按 `v1` 记为历史事实；验收严格区分 `true`（实测通过）、`false`（未通过）与 `null`（尚未验证）。

---

## 系统交互架构

![系统交互架构](docs/images/interaction-sequence-v2.webp)

---

## 快速开始

### 方式一：接入现有 Agent（推荐 · MCP + Skill）

适用于 **Codex、Claude Code、Cursor、DSH** 及任何支持本地 `stdio` MCP 的客户端。

**1. 安装 `intentos-mcp`**（需提前安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)）

下载并解压 [IntentOS-MCP-0.3.0.zip](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v0.3.0/IntentOS-MCP-0.3.0.zip)，在解压目录运行：

```sh
uv tool install --python 3.12 ./intentos_mcp-0.3.0-py3-none-any.whl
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

> **让 AI 日常自动对齐颗粒度**：支持 Agent Skills 的宿主建议一并加载包内 `skills/intentos/SKILL.md`——之后你照常用自然语言跟 AI 正常聊天，它就会在动手改代码前**自动**先调用 IntentOS 对齐颗粒度、遵循你的个人框架并维护项目基线，无需每次手动提醒。

**3. 开新会话验证**

- **验证宽泛需求对齐**：`请用 IntentOS 处理：我要做一个前端，先帮我对齐工程形态与首期范围，别急着动手写代码。`
- **验证口语边界拆解**：`请用 IntentOS 整理这条需求，先给我任务清单，别动代码。先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。要不要顺便把错误码统一重构一下？Redis 集群支持下个版本再做。`
- **验证渐进式蓝图采纳**：`帮我查看 IntentOS 的 indie_saas 渐进式技术栈蓝图，如果合适就帮我采纳为全局默认框架。`

---

### 方式二：源码运行 CLI

需要 **Python 3.11+** 与 **uv**：

```sh
uv sync --frozen

# 1. 查看可选渐进式技术栈蓝图，并按需采纳为个人默认框架
uv run intentos profile blueprints
uv run intentos profile blueprints indie_saas
uv run intentos profile adopt indie_saas

# 2. 体验口语拆解与智能路由
uv run intentos translate \
  '先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。要不要顺便把错误码统一重构一下？Redis 集群支持下个版本再做。' \
  --contains '限流'

uv run intentos dispatch '改成 60' --engine local --json
uv run intentos dispatch '改成 60' \
  --history '把 /api/export 限流阈值设成 100' \
  --context '上次改的是 /api/export 每分钟最大请求数。' \
  --engine local --json

# 3. 按需查看工程卫生与审查清单 / 扫描历史纠偏候选习惯
uv run intentos review engineering_hygiene
uv run intentos profile scan
```

<details>
<summary>查看完整 CLI 命令（版本对比、核对交付、接入自定义模型或 Codex 引擎）</summary>

```sh
# 查看意图、导出任务交接包、对比版本与核对文本交付（ID 替换为返回编号）
uv run intentos show ID
uv run intentos handoff ID
uv run intentos diff ID
uv run intentos verify ID --revision 1 --file delivery.txt

# 连接 OpenAI 兼容 /chat/completions 接口作为转译引擎
INTENTOS_BASE_URL="https://your-endpoint/v1" \
INTENTOS_MODEL="your-model" \
INTENTOS_API_KEY="your-key" \
uv run intentos translate '先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。' --engine model

# 或复用本机已登录的 Codex CLI
INTENTOS_MODEL_PROVIDER=codex INTENTOS_MODEL="your-codex-model" \
uv run intentos translate '先把 /api/export 加上每分钟限流，Redis 集群以后再说。' --engine model
```

</details>

---

### 方式三：HTTP OpenAPI 服务

```sh
uv run intentos serve --port 8765
```

绑定本机回环地址，访问 `http://127.0.0.1:8765/docs` 即可在线调试完整 OpenAPI 接口（`/v1/dispatch`、`/v1/intents/*`、`/v1/projects/*`、`/v1/profile/*`、`/v1/review-methods`），根路径 `/` 提供服务自描述发现信息。

---

## MCP 工具一览

`intentos-mcp` 通过标准 `stdio` 暴露 11 个工具，宿主启动后通过 `tools/list` 自动发现完整 JSON Schema（所有只读工具均标注 `readOnlyHint=True`）：

| Tool | Access | 说明 |
| --- | --- | --- |
| `dispatch` | Write | 单轮口语路由，自动带入生效偏好，返回 `ready`、`needs_reading` 或 `awaiting_user` |
| `profile_read` | Read-only | 读取生效个人/项目偏好、待确认提案、渐进式技术栈蓝图（如 `indie_saas`）及历史摩擦候选 |
| `profile_update` | Write | 经用户确认后提议（`propose`）、激活/替代（`confirm`）、作废（`revoke`）规则或采纳蓝图 |
| `review_guide` | Read-only | 按需读取 14 套审查方法目录或单项清单（含 `engineering_hygiene`、`diagnosis`、`prototype` 等） |
| `project_start` | Write | 将已确认意图、初始任务、原话出处与预先约定的验收条件登记为项目 `v1` |
| `project_prepare` | Read-only | 读取最新基线、用户原话与当前可见材料，生成变更影响分析输入 |
| `project_change` | Write | 原子提交版本升级，为每个现有任务标记 `continue / modify / stop` 并同步更新验收 |
| `project_handoff` | Read-only | 返回当前待办、原话出处、有效红线、生效偏好、最新验收与上下文防腐烂交接指引 |
| `project_version` | Read-only | 查看项目最新版或任意历史版本号（`revision`）的完整快照 |
| `project_delivery` | Write | 按原版本号记录实际交付工作与逐项验收证据（`true` / `false` / `null`） |
| `project_deliveries` | Read-only | 查询全部交付与证据历史（包含旧版本的迟到交付记录） |

---

## 设计原则与适用边界

- **Local-first**：所有意图、版本快照、个人偏好与验收证据均保存在本机 SQLite（MCP 默认 `~/.intentos/mcp.sqlite3`，CLI 默认 `.intentos/workspace.sqlite3`），无云端依赖。
- **Zero Execution Authority**：IntentOS 不读写你的业务代码、不执行 Shell 命令、不替代宿主权限体系；所有执行与最终拍板始终归属宿主 Agent 与用户。
- **No Silent Drift & No Memory Rot**：未经确认的临时念头不改写项目基线；未经确认的偏好不偷偷生效，旧偏好被覆盖后自动标为 `superseded`；缺少客观依据的验收项必须标为 `null`，绝不自动标绿。
