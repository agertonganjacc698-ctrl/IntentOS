<div align="center">

# IntentOS

**The Personal Intent, Engineering Guardrail & Context Layer for AI Coding Agents.**

**不会写提示词、不懂技术栈也能稳稳做项目——用大白话跟 AI 聊，让它自动对齐颗粒度、按工程节奏推进，而且越用越懂你。**

[![Release](https://img.shields.io/github/v/release/agertonganjacc698-ctrl/IntentOS?label=Release&color=2563eb)](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v0.3.0)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776ab?logo=python&logoColor=white)](pyproject.toml)
[![MCP](https://img.shields.io/badge/Protocol-MCP%20%7C%20Skill%20%7C%20HTTP-0f766e)](integrations/mcp/README.md)
[![Local-First](https://img.shields.io/badge/Storage-Local%20SQLite-475569)](#设计原则与适用边界)

[下载 v0.3.0](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v0.3.0) · [它解决什么痛点](#用-ai-做项目为什么总是半途翻车) · [v0.3.0 核心升级](#v030-新能力越用越懂你的个人工程框架) · [实战案例](#实战案例三轮真实迭代看懂-intentos) · [快速接入](#快速开始) · [MCP 工具](#mcp-工具一览)

</div>

<br />

![IntentOS Workflow](integrations/mcp/assets/workflow-v2.webp)

---

## 一句话看懂 IntentOS 是什么

你照常在 **Codex、Claude Code、Cursor、DSH** 或自己的 Agent 里用大白话聊天，**IntentOS** 安静地站在你和 AI 中间，帮你把三件最容易翻车的事管起来：

1. **把“大白话/许愿”对齐成能干活的工程指令**：没说清就用大白话问清楚，绝不随手糊一个单文件 HTML 或瞎加戏。
2. **帮不懂工程和上下文管理的人兜住底线**：小步推进、守住红线、防“顺便优化”改崩旧代码、防 AI 假修复报错；聊久了直接用极简交接包开新会话，不失忆。
3. **沉淀属于你自己的专属框架与偏好（Looping）**：内置渐进式技术栈蓝图，也能把你每次纠偏和确认过的习惯记在本地——**越用问得越少，换个 AI 工具照样无缝继承**。

> **IntentOS 不替代你的 AI，也不抢执行权。** 读文件、写代码、跑命令始终由你现有的 Agent 在你的授权下完成；所有记录只存在你本机的 SQLite 数据库里。

---

## 用 AI 做项目，为什么总是半途翻车？

不管你是第一次做产品的新手，还是天天用 AI 写代码的工程师，踩的坑其实高度一致：

| 常见翻车现场 | 直接跟 AI 聊 / 普通提示词扩写 | 接入 IntentOS v0.3.0 后 |
| --- | --- | --- |
| **许愿式需求**：*“我要做一个前端 / 类似小红书 / 接个支付”* | AI 随手糊个单文件 `index.html` 交差，或盲猜技术栈做出跑不起来的庞大半成品 | **清晰度门禁 + 四维对齐**：用非技术大白话确认原型还是正式工程、首版不做清单，并给出渐进式默认方案 |
| **一句话混着好几层意思**：*“先加 A，别动 B，顺便优化 C，D 以后做”* | AI 借“顺便优化”顺手大改十几个无关文件（代码漂移），把原本好好的核心逻辑改崩 | 拆成 **Now / Boundary / Pending / Later**，**“顺便项”自动隔离为待确认**，每条绑定原话编号 |
| **甩报错修 Bug**：*“报错了 TypeError，修复它”* | AI 用空 `try/catch` 吞错、加 `@ts-ignore` 或写死特例敷衍，陷入越修越崩的死循环 | 自动注入**反假修复护栏**：先复现定位根因、禁止吞错与特例敷衍、修完必须给实测证据 |
| **高风险操作一句话直干**：*“跑数据库迁移 / 批量重构 / 直接上线”* | 终端型 Agent 直接改炸本地库或覆盖关键配置，难回滚 | **高破坏半径门禁**：未明确确认计划前先拦截，输出影响范围与执行方案再动手 |
| **不懂工程管理与上下文腐烂**：聊到第 30 轮改主意、换新会话 | AI 忘掉前面定好的红线，新旧要求打架，重复返工 | **原子基线（`v1 → v2`）+ 防腐烂交接**：新会话拉 `project_handoff` 只拿当前待办、有效红线与最新验收 |
| **换一个 AI 工具就从头调教** | Cursor 里记住的习惯，换到 Codex / Claude Code 全部归零；普通记忆还会新旧冲突 | **跨宿主偏好进化环（Looping）**：从真实纠偏中提炼习惯、经确认生效、改口自动作废旧规，所有 MCP Agent 共享 |

---

## 核心能力全景

![核心能力全景](docs/images/capability-mindmap-v2.webp)

---

## v0.3.0 新能力：越用越懂你的个人工程框架

### 1. 渐进式技术栈蓝图（没有自己的框架？直接按阶段用）

很多独立开发者和新手做项目时卡在“不知道怎么选技术栈”，要么太简陋（一个 HTML 凑合），要么一上来配十几个服务直接劝退。IntentOS 内置 **3 套可选渐进式蓝图**（`indie_saas`、`web_app`、`local_service`），**绝不强绑定，用到哪一步再解锁哪一步**：

| 阶段 | 以 `indie_saas` 蓝图为例 | 何时启用 |
| --- | --- | --- |
| **Stage 0 · 起步 MVP** | **GitHub**（版本控制）· **Codex / Claude Code / Cursor**（编码）· **Vercel**（部署）· **Supabase**（后端 + PostgreSQL） | 第一天先跑通 1 个核心闭环，拒绝过度设计 |
| **Stage 1 · 商业化必备** | **Clerk / Supabase Auth**（登录）· **Stripe**（支付）· **Resend**（邮件）· **Upstash Redis**（限流缓存）· **Namecheap + Cloudflare DNS**（域名解析） | 需要真实用户登录、收费或防刷时按需接入 |
| **Stage 2 · AI 检索与运维** | **Supabase `pgvector` → Pinecone**（向量库）· **PostHog**（数据分析）· **Sentry**（报错监控） | 有真实流量与线上反馈后再启用 |

你可以一键采纳其中一套作为默认框架，也可以随时补充或替换成自己的国内栈 / 公司栈（例如 `uv run intentos profile adopt indie_saas --notes "数据库用自托管 PostgreSQL"`）。

### 2. 跨 Agent 偏好进化环（越用越聪明，零记忆污染）

不同于普通 Agent 偷偷把一次性特例记成永久记忆、导致后期新旧规则打架，IntentOS 的进化环坚持三条铁律：

- **只从真实摩擦里学**：`profile_read(scan_candidates=True)` 自动扫描历史澄清（`answer`）、纠偏（`correct`）和高频红线，提炼带原话出处的候选规则。
- **经你确认才生效，改口自动覆盖旧规**：状态严格走 `proposed → active → superseded / revoked`，分 **全局习惯（`global`）** 与 **单项目约定（`project:<id>`）**，换方案时旧规则自动标为 `superseded`，绝不精神分裂。
- **自动注入下一次对话，跨所有 Agent 共享**：生效偏好自动带入 `dispatch` 与 `project_handoff`——第 1 次说“帮我做一个前端”会拦住确认，采纳蓝图后第 2 次直接按你的专属框架对齐，换到 Codex / Claude Code / Cursor 照样生效。

### 3. 上下文防腐烂与按需审查库（`review_guide`）

- **干净会话续接（`context_hygiene`）**：`project_handoff` 天然是一份高信噪比交接卡；聊久了直接开新会话读取它，立刻恢复最新待办、有效红线和验收条件，甩掉几百轮废话。
- **14 套按需审查方法（`review_guide`）**：含 `engineering_hygiene`（小步垂直切片、Git 检查点、密钥隔离）、`requirements`、`alternatives`、`diagnosis`、`prototype`、`incremental`、`interaction` 等。简单任务零开销跳过，遇到真正影响成败的决策再按需加载，纯只读、不调模型、不写库。

---

## 实战案例：三轮真实迭代看懂 IntentOS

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

### 方式一：3 分钟接入你现有的 Agent（推荐 · MCP + Skill）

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

**3. 开新会话试一试**

- **试一下防许愿对齐**：`请用 IntentOS 处理：我要做一个前端，先帮我对齐方案，别直接写 HTML。`
- **试一下口语边界拆解**：`请用 IntentOS 整理这条需求，先给我任务清单，别动代码。先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。要不要顺便把错误码统一重构一下？Redis 集群支持下个版本再做。`
- **试一下采纳个人技术栈蓝图**：`帮我查看 IntentOS 的 indie_saas 渐进式技术栈蓝图，如果合适就帮我采纳为全局默认框架。`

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
