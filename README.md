<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg">
  <img alt="IntentOS" src="docs/images/logo-light.svg" width="320">
</picture>

<br />

<h3><strong>Keep AI coding projects aligned from Day 0 to production</strong></h3>

<p>1 local MCP · 11 tools · 0 execution hijacking · every requirement, change &amp; acceptance traceable.</p>

<p>插在你和 AI 编程工具之间的本地意图与构建防失控层：开工前选对方案，构建中防换栈与叠补丁，多文件夹项目互不串味。</p>

<p>
  <strong><a href="#概览">概览</a></strong> &nbsp;·&nbsp;
  <strong><a href="#核心特点与优势">核心优势</a></strong> &nbsp;·&nbsp;
  <strong><a href="#个人框架与多项目隔离">个人框架与隔离</a></strong> &nbsp;·&nbsp;
  <strong><a href="#实战案例">实战案例</a></strong> &nbsp;·&nbsp;
  <strong><a href="#快速开始">快速开始</a></strong> &nbsp;·&nbsp;
  <strong><a href="#mcp-工具">MCP 工具</a></strong>
</p>

<p>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/stargazers"><img src="https://img.shields.io/github/stars/agertonganjacc698-ctrl/IntentOS?style=flat&color=0f766e&label=Stars" alt="GitHub Stars"></a>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v1.0.0"><img src="https://img.shields.io/github/v/release/agertonganjacc698-ctrl/IntentOS?style=flat&color=2563eb&label=Release" alt="Release"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-3776ab?style=flat" alt="Python 3.11+"></a>
  <a href="integrations/mcp/README.md"><img src="https://img.shields.io/badge/MCP-11%20Tools-0f766e?style=flat" alt="MCP 11 Tools"></a>
  <a href="#边界"><img src="https://img.shields.io/badge/Storage-Local%20SQLite-475569?style=flat" alt="Local SQLite"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache--2.0%20with%20conditions-d97706?style=flat" alt="License: Apache-2.0 with conditions"></a>
</p>

<p>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v1.0.0/IntentOS-MCP-1.0.0.zip"><img src="https://img.shields.io/badge/DOWNLOAD_v1.0.0-0F766E?style=for-the-badge&logo=github&logoColor=white" alt="Download v1.0.0"></a>
  <a href="integrations/mcp/README.md"><img src="https://img.shields.io/badge/MCP_SETUP_GUIDE-1E293B?style=for-the-badge&logo=modelcontextprotocol&logoColor=white" alt="MCP Setup Guide"></a>
  <a href="#快速开始"><img src="https://img.shields.io/badge/CLI_%26_OPENAPI-2563EB?style=for-the-badge&logo=fastapi&logoColor=white" alt="CLI and OpenAPI"></a>
</p>

<p><em>⭐ If IntentOS helps keep your AI coding projects from going off the rails, consider starring this repo.</em></p>

</div>

<br />

![IntentOS Workflow](integrations/mcp/assets/workflow-v2.webp)

---

## 概览

用 AI 写项目最常见的困境是：**前两天进展飞快，做到一半却越改越乱、改一个坏两个，最后只能推倒重来，或者本地能跑却根本上不了线。**

**IntentOS** 通过一个轻量本地 MCP（11 个工具，零外部依赖）接入 **Codex、Claude Code、Cursor、DSH** 或自研 Agent，在项目全流程提供四件事：

1. **开工前先对齐（Day 0）**：把口语需求拆成可追溯原话的任务与红线；关键信息不清时用大白话先问 1 个核心问题，并主动对比更省坑的主流技术方案再动工。
2. **构建中防失控（Day 1 → N）**：按“最小可运行骨架 → 垂直切片”推进；遇到中途见新换栈、层层叠补丁、假数据冒充真功能或三轮修 Bug 死循环时主动刹车与熔断。
3. **上线前主动补盲区**：在公开发布、生产部署或接入敏感数据/支付等关键节点静默巡检隐私、许可协议、密钥暴露、数据库权限（RLS）与生产构建缺口（平时小改动零打扰）。
4. **多文件夹隔离与个人习惯进化**：按项目目录（`workspace_root`）精准找回对应项目，跨项目共享通用个人习惯，单项目技术栈互不串味；会话变长后凭交接包直接开新会话续接。

> IntentOS 不替代你现有的 AI 工具，也不接管文件读写和命令执行权限；所有记录仅保存在本机 SQLite。

---

## 核心特点与优势

- **用大白话提需求，开工前就选对路**
  需求太宽泛时，AI 会用非技术语言先问 1 个最关键的问题并给出推荐方案；即便你已经点名了某项技术，若有明显更省坑、更易上线的主流现成替代方案，也会在写代码前先做简明对比，避免做到一半才后悔返工。
- **改口不跑偏，红线不越界**
  一句话里同时夹杂“现在要做、别动某处、顺便想想、以后再说”，系统自动拆成独立条目并绑定原话；“顺便优化”的旁路想法会被隔离到待确认区，防止 AI 借机大改无关文件。
- **敢于叫停与提醒，防中途换栈、叠补丁与烂尾**
  不盲目顺从有缺陷的做法：中途看到新技术或新项目想临时换栈时触发刹车（`pivot_warning`），先算迁移代价并建议把新灵感留给下一版；同一任务反复修 2–3 轮仍未通过或需求连续变轨时自动触发熔断与预警（`circuit_breaker` / `scope_churn_watch`），先回滚定位根因，不再层层叠补丁。
- **真假数据透明、防假修复与上线前 5 项硬自检**
  修报错要求复现根因并实测，禁止空 `try/catch`、`@ts-ignore` 吞错敷衍；明确区分模拟数据与真实链路，禁止用假数据冒充真实功能通过验收；遇到发版/上线里程碑时静默巡检密钥、硬编码 `localhost`、服务端鉴权与数据库行级权限（RLS）、许可合规与真实生产构建。
- **多项目按文件夹隔离，全局习惯跨 Agent 共享**
  每个项目通过 `workspace_root` 绑定到具体目录，新开会话或切换不同 AI 工具打开同一文件夹时自动找回 `project_id`（附版本乐观锁防多 Agent 互相覆写）；通用习惯走 `global`，具体技术栈走 `project:<id>`，也可按需用 `INTENTOS_DB` 物理分库。
- **不绑定工具，不接管权限，数据全在本机**
  支持标准 MCP、Skill、CLI 与 OpenAPI HTTP；所有代码读写与命令执行仍在你的原工具和授权下完成，无云端上报。

---

## 对比

| 场景 | 直接对话 / 常规提示词扩写 | IntentOS v1.0.0 |
| --- | --- | --- |
| 从零搭项目 / 对标成熟产品 | 易做成一次性玩具实现，或未比较替代方案就盲目开写 | 清晰度门禁 + 四维对齐 + 开工前主流替代方案对比，先定首版不做清单与最小骨架 |
| 中途见新换栈 / 灵感乱插 | 照单全收半路拆地基，新旧栈混在一起烂尾 | 中途换栈刹车（`pivot_warning`），对比迁移代价并默认暂存灵感至下一阶段（`no_change`） |
| 改一个坏两个 / 修 Bug 死循环 | 在污染上下文里不断叠补丁，越改越重直到推倒重来 | 垂直切片推进 + `circuit_breaker` 熔断 + `scope_churn_watch` 变轨预警 + 干净新会话续接 |
| 报错修复与假数据幻觉 | 用空 `try/catch`、`@ts-ignore` 或假数组冒充真功能 | 反假修复护栏 + 显式区分模拟数据与真实链路，禁止假数据通过真实功能验收 |
| 交流误差（举例写死 / 过度注释） | 把“比如 A”硬编码成唯一规则；堆满次级标签与营销口吻 | 提炼举例背后的通用原则；靠结构与层级自明，克制直接 |
| 高破坏半径操作与上线最后十米 | 直接改库/上线，漏掉密钥、RLS、隐私或生产构建 | 未确认计划前先拦截；发版/上线里程碑静默巡检 5 项生产阻塞缺口 |
| 多文件夹项目与多 Agent 切换 | 找不到对应项目、技术栈串味、长会话遗忘红线 | `workspace_root` 目录绑定 + `global` / `project:<id>` 分层隔离 + `project_handoff` 浓缩续接 |

---

## 核心能力

![核心能力全景](docs/images/capability-mindmap-v3.webp)

---

## 个人框架与多项目隔离

![渐进式技术栈蓝图与偏好进化环](docs/images/blueprint-and-loop-v3.webp)

内置 3 套可选渐进式蓝图（`indie_saas`、`web_app`、`local_service`），按阶段解锁，先打通 1 条端到端最小可运行骨架再按垂直切片叠加功能；以 `indie_saas` 为例：

| 阶段 | 组件 | 启用时机 |
| --- | --- | --- |
| **Stage 0 · MVP 骨架** | GitHub · Codex / Claude Code / Cursor · Vercel · Supabase | 第 1 天打通 1 条端到端真链路与部署通道 |
| **Stage 1 · 商业化** | Clerk / Supabase Auth · Stripe · Resend · Upstash Redis · Namecheap + Cloudflare DNS | 需要登录、收费、防刷或自定义域名 |
| **Stage 2 · 增长运维** | Supabase `pgvector` → Pinecone · PostHog · Sentry | 有真实流量与线上反馈 |

### 多文件夹与多 Agent 协同隔离

| 维度 | 工作方式 | 解决什么问题 |
| --- | --- | --- |
| **目录锚定** | `project_start` 绑定 `workspace_root` 与 `name`，`project_version(workspace_root=...)` 按目录反查 | 新会话或切换 Agent 打开任意文件夹时精准找回对应 `project_id`，不建重、不串项目 |
| **偏好分层** | 通用个人习惯存 `scope="global"`，单项目技术栈存 `scope="project:<id>"` | 跨项目越用越懂你，同时不同技术栈的文件夹互不污染 |
| **并发保护** | SQLite 写锁 + `project_change` 的 `base_revision` 乐观锁 | 同一文件夹多 Agent 协作时不静默覆盖版本（文件隔离配合垂直切片或 Git 分支） |
| **物理分库（可选）** | 在项目级 MCP 配置中设置 `INTENTOS_DB=./.intentos/workspace.sqlite3` | 敏感项目可与本机其他项目彻底物理隔离 |

- **偏好进化环**：`profile_read(scan_candidates=True)` 从历史澄清与纠偏提取带出处候选，经用户确认才生效，改口时旧规自动标为 `superseded`。
- **按需工程审查**：`review_guide` 提供 14 套纯只读检查清单（含 `engineering_hygiene`、`alternatives`、`change`、`diagnosis`、`prototype` 等），简单改动零开销跳过。

---

## 实战案例

以线上导出接口 `/api/export` 的三轮迭代为例：

### Round 1 · 拆解边界

![Intent Decomposition](docs/images/intent-decomposition-v2.webp)

```text
v1  任务交接
  U1.1  当前优先项 · 先把 /api/export 加上每分钟限流
  U1.2  限制       · 别动现有的登录鉴权逻辑
  U1.3  待讨论     · 要不要顺便把错误码统一重构一下
  U1.4  延期项     · Redis 集群支持下个版本再做
```

### Round 2 · 智能路由

| 输入与上下文 | 路由 | 动作 |
| --- | --- | --- |
| 宽泛许愿、中途换技术栈、缺少唯一指代或高破坏半径操作 | `translate → ask` | 拦截盲目执行，返回 1 个非技术澄清/刹车问题与默认建议 |
| 夹带边界/“顺便优化”、含举例说明、报错修复或上线里程碑 | `translate` | 输出带原话出处、替代方案对比或巡检护栏的结构化任务包 |
| 前文已明确对象与参数，或已由生效偏好覆盖 | `direct` | 零开销放行，附带必要前文与生效偏好 |

### Round 3 · 变更与交接

> 「单机限流先停掉，这版直接做租户级配额；不动登录鉴权照旧。」

![项目变更流程](docs/images/change-workflow-v2.webp)

- 原 `rate-limit` 标为 `stop`（并提醒清理遗留死代码），新增 `tenant-quota` 与新版验收，红线 `U1.2` 自动延续至 `v2`。
- 新会话读取 `project_handoff` 仅加载当前待办、红线、生效偏好、最新验收与 `context_hygiene`（含 `patch_stacking_watch`、`circuit_breaker`、`scope_churn_watch`）；旧版迟交按原版本留存，验收严格区分 `true` / `false` / `null`。

---

## 系统交互架构

![系统交互架构](docs/images/interaction-sequence-v2.webp)

---

## 快速开始

### MCP + Skill

1. 安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)，下载并解压 [IntentOS-MCP-1.0.0.zip](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v1.0.0/IntentOS-MCP-1.0.0.zip)：

```sh
uv tool install --python 3.12 ./intentos_mcp-1.0.0-py3-none-any.whl
uv tool dir --bin
```

2. 在 Agent 中配置本地 `stdio` 服务（支持 Skill 的宿主一并加载包内 `skills/intentos/SKILL.md`）：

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
<summary>Codex CLI · DSH · 按文件夹物理分库配置</summary>

```sh
# Codex CLI（macOS / Linux）
codex mcp add intentos -- "$(uv tool dir --bin)/intentos-mcp"

# DSH（不修改日常 profile）
PATH="$(uv tool dir --bin):$PATH" dsh --profile headless --patch ./dsh.patch.yml '请列出 IntentOS 可用的工具'
```

```json
{
  "mcpServers": {
    "intentos": {
      "command": "/absolute/path/to/intentos-mcp",
      "args": [],
      "env": { "INTENTOS_DB": "/absolute/path/to/project/.intentos/workspace.sqlite3" }
    }
  }
}
```

Windows 与详细步骤见 [integrations/mcp/README.md](integrations/mcp/README.md)。

</details>

3. 新开会话验证：

> 请用 IntentOS 整理这条需求，先给我任务清单，别动代码。先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。要不要顺便把错误码统一重构一下？Redis 集群支持下个版本再做。

### CLI & HTTP

```sh
uv sync --frozen

# 蓝图与偏好
uv run intentos profile blueprints indie_saas
uv run intentos profile adopt indie_saas
uv run intentos profile scan

# 查看按目录绑定的项目
uv run intentos projects --workspace /path/to/your-repo

# 路由、转译与防失控审查清单
uv run intentos translate \
  '先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。要不要顺便把错误码统一重构一下？Redis 集群支持下个版本再做。' \
  --contains '限流'
uv run intentos dispatch '改成 60' \
  --history '把 /api/export 限流阈值设成 100' \
  --context '上次改的是 /api/export 每分钟最大请求数。' \
  --engine local --json
uv run intentos review engineering_hygiene

# 本地 OpenAPI 服务（http://127.0.0.1:8765/docs）
uv run intentos serve --port 8765
```

<details>
<summary>更多 CLI 命令与模型引擎配置</summary>

```sh
uv run intentos show ID
uv run intentos handoff ID
uv run intentos diff ID
uv run intentos verify ID --revision 1 --file delivery.txt

# OpenAI 兼容 /chat/completions 端点
INTENTOS_BASE_URL="https://your-endpoint/v1" INTENTOS_MODEL="your-model" INTENTOS_API_KEY="your-key" \
uv run intentos translate '先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。' --engine model

# 本机已登录的 Codex CLI
INTENTOS_MODEL_PROVIDER=codex INTENTOS_MODEL="your-codex-model" \
uv run intentos translate '先把 /api/export 加上每分钟限流，Redis 集群以后再说。' --engine model
```

</details>

---

## MCP 工具

| Tool | Access | 职责 |
| --- | --- | --- |
| `dispatch` | Write | 单轮路由（自动注入生效偏好），返回 `ready`、`needs_reading` 或 `awaiting_user` |
| `profile_read` | Read-only | 读取生效偏好、待确认提案、渐进式蓝图与历史摩擦候选 |
| `profile_update` | Write | 经确认提议、激活/替代、作废偏好规则或采纳蓝图（支持 `global` 与 `project:<id>`） |
| `review_guide` | Read-only | 按需读取 14 套审查清单（含 `engineering_hygiene`、`alternatives`、`change`、`diagnosis` 等） |
| `project_start` | Write | 登记已确认意图、任务、原话出处与验收基线（`v1`），可选绑定 `workspace_root` 与 `name` |
| `project_prepare` | Read-only | 基于当前基线与可见材料生成变更影响分析输入（含中途换栈 `pivot_warning`） |
| `project_change` | Write | 原子升级版本并逐项标记 `continue / modify / stop` 与新版验收 |
| `project_handoff` | Read-only | 返回当前待办、红线、生效偏好、最新验收与 `context_hygiene`（含熔断与变轨预警） |
| `project_version` | Read-only | 查看指定版本快照，或省略 `project_id` 按 `workspace_root` 查找当前文件夹项目 |
| `project_delivery` | Write | 按原版本号记录实际交付与逐项证据（`true` / `false` / `null`） |
| `project_deliveries` | Read-only | 查看全部交付与证据历史（含旧版迟交） |

---

## 边界

- **Local-first**：数据保存在本机 SQLite（MCP 默认 `~/.intentos/mcp.sqlite3`，CLI 默认 `.intentos/workspace.sqlite3`，可按文件夹配置 `INTENTOS_DB` 分库）。
- **Zero Execution Authority**：不读写业务代码、不执行命令，权限与最终确认归属宿主与用户。
- **No Silent Drift**：未确认想法不改基线，未确认偏好不生效，未验证验收项保持 `null`，假数据不得冒充真实功能通过。

---

## 许可协议

本项目采用 **[Apache-2.0 with Additional Conditions](LICENSE)**：个人学习、研究及组织内部研发工作流免费使用；未经书面商业授权，禁止将本项目及其衍生作品包装为付费商业产品或面向第三方提供收费托管 SaaS / MCP / API 服务，且不得移除版权与协议声明。
