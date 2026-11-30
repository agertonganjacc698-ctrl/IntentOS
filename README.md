<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg">
  <img alt="IntentOS" src="docs/images/logo-light.svg" width="320">
</picture>

<br />

<h3><strong>Keep AI coding projects aligned from Day 0 to production</strong></h3>

<p>Local-first · 0 execution hijacking · every requirement, change &amp; acceptance traceable.</p>

<p>插在你和 AI 编程工具之间的本地防失控层：开工前选对方案，构建中防换栈与叠补丁，多文件夹项目互不串味。</p>

<p>
  <strong><a href="#概览">概览</a></strong> &nbsp;·&nbsp;
  <strong><a href="#核心特点与优势">核心优势</a></strong> &nbsp;·&nbsp;
  <strong><a href="#个人框架与多项目隔离">框架与隔离</a></strong> &nbsp;·&nbsp;
  <strong><a href="#实战案例">实战案例</a></strong> &nbsp;·&nbsp;
  <strong><a href="#快速开始">快速开始</a></strong>
</p>

<p>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/stargazers"><img src="https://img.shields.io/github/stars/agertonganjacc698-ctrl/IntentOS?style=flat&color=0f766e&label=Stars" alt="GitHub Stars"></a>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v1.0.0"><img src="https://img.shields.io/github/v/release/agertonganjacc698-ctrl/IntentOS?style=flat&color=2563eb&label=Release" alt="Release"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-3776ab?style=flat" alt="Python 3.11+"></a>
  <a href="#边界"><img src="https://img.shields.io/badge/Storage-Local%20SQLite-475569?style=flat" alt="Local SQLite"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache--2.0%20with%20conditions-d97706?style=flat" alt="License: Apache-2.0 with conditions"></a>
</p>

<p>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v1.0.0/IntentOS-MCP-1.0.0.zip"><img src="https://img.shields.io/badge/DOWNLOAD_v1.0.0-0F766E?style=for-the-badge&logo=github&logoColor=white" alt="Download v1.0.0"></a>
  <a href="#快速开始"><img src="https://img.shields.io/badge/QUICK_START-1E293B?style=for-the-badge&logo=terminal&logoColor=white" alt="Quick Start"></a>
  <a href="integrations/mcp/README.md"><img src="https://img.shields.io/badge/SETUP_GUIDE-2563EB?style=for-the-badge&logo=bookstack&logoColor=white" alt="Setup Guide"></a>
</p>

<p><em>⭐ If IntentOS helps keep your AI coding projects from going off the rails, consider starring this repo.</em></p>

</div>

<br />

![IntentOS Workflow](integrations/mcp/assets/workflow-v2.webp)

---

## 概览

用 AI 做项目最常见的困境是：**前两天进展飞快，做到一半却越改越乱、改一个坏两个，最后只能推倒重来，或者本地能跑却根本上不了线。**

**IntentOS** 安装在你的电脑本地，直接配合 **Codex、Claude Code、Cursor、DSH** 等常用 AI 编程工具使用，在项目全流程帮你守住四件事：

1. **开工前先选对路（Day 0）**：把口语需求拆清“做什么、别动哪、以后再说”；关键信息不清楚时用大白话先问 1 个核心问题，并主动对比更省坑的主流方案再动工。
2. **构建中防失控（Day 1 → N）**：按“最小可运行骨架 → 逐个完整功能”推进；遇到中途看到新技术想换栈、反复叠补丁、假数据冒充真功能或修 Bug 陷入死循环时主动刹车与熔断。
3. **上线前主动补盲区**：在公开发布、生产部署或接入敏感数据/支付等关键节点，静默检查隐私、协议、密钥、数据库权限与生产构建缺口（平时小改动零打扰）。
4. **多文件夹互不串味，习惯越用越懂你**：按项目文件夹自动识别并隔离不同项目；你的通用个人习惯存在本机，切换不同 AI 工具照样生效，对话变长后新开会话也能干净续接。

> IntentOS 不替代你现有的 AI 工具，也不接管文件读写和命令执行权限；所有数据仅保存在本机。

---

## 核心特点与优势

- **用大白话提需求，开工前就选对路**
  需求太宽泛时，AI 会用日常语言先问 1 个最关键的问题并给出推荐方案；即便你已经点名了某种做法，若有明显更省坑、更易上线的主流替代方案，也会在动手前简明对比，避免做到一半才后悔返工。
- **改口不跑偏，红线不越界**
  一句话里同时混着“现在要做、别动某处、顺便想想、以后再说”，系统自动拆清并绑定你的原话；“顺便优化”的旁路想法会被隔离在待确认区，防止 AI 借机大改无关代码。
- **敢于叫停与提醒，防中途换栈、叠补丁与烂尾**
  不盲目顺从有缺陷的做法：中途看到新技术或新项目想临时换栈时主动刹车，先算迁移代价并建议把新灵感留给下一版；同一任务反复修改多次仍未跑通或需求频繁变轨时自动预警熔断，先定位根因，不再层层叠补丁。
- **真假数据透明、防假修复与上线前硬自检**
  修报错要求定位根因并实测，禁止吞错敷衍；明确区分模拟数据与真实链路，禁止拿假数据冒充真实功能通过验收；遇到发版或上线节点时，自动排查密钥暴露、硬编码本地地址、权限规则、许可合规与生产构建问题。
- **多文件夹严格隔离，通用习惯跨工具复用**
  每个项目自动绑定到具体文件夹，新开会话或切换不同 AI 工具打开同一目录时直接找回对应进度；通用工作习惯全局共享，具体项目的技术栈独立隔离，互不干扰。
- **不绑定工具，不接管权限，数据全在本机**
  装一次即可接入 Codex、Claude Code、Cursor、DSH 等常见工具；所有代码读写与命令执行仍在你的原工具和授权下完成，无任何云端上报。

---

## 对比

| 场景 | 直接对话 / 常规提示词扩写 | IntentOS v1.0.0 |
| --- | --- | --- |
| 从零搭项目 / 对标成熟产品 | 易做成一次性玩具实现，或未比较替代方案就盲目开写 | 先用大白话对齐目标与首版不做清单，开工前主动对比主流替代方案 |
| 中途见新换栈 / 灵感乱插 | 照单全收半路拆地基，新旧代码混在一起烂尾 | 主动刹车并列出迁移代价，默认先把首版跑通、把新灵感留给下一阶段 |
| 改一个坏两个 / 修 Bug 死循环 | 在冗长对话里不断叠补丁，越改越重直到推倒重来 | 逐个完整功能推进 + 多次失败自动熔断 + 频繁变轨预警 + 干净新会话续接 |
| 报错修复与假数据幻觉 | 吞掉报错敷衍，或用假数组冒充真实功能已跑通 | 要求复现根因并实测，严格区分模拟数据与真实链路 |
| 交流误差（举例写死 / 过度注释） | 把“比如 A”硬编码成唯一规则；堆满多余标签与营销腔 | 提炼举例背后的通用原则；靠结构与层级自明，克制直接 |
| 高风险操作与上线最后十米 | 直接改库或上线，漏掉密钥、权限、隐私或生产构建 | 高风险操作先确认计划；发版/上线前静默巡检 5 项生产阻塞缺口 |
| 多文件夹项目与切换 AI 工具 | 找不到对应项目、技术栈串味、长会话遗忘红线 | 按目录自动绑定与隔离项目，通用习惯与单项目规则分层管理 |

---

## 核心能力

![核心能力全景](docs/images/capability-mindmap-v3.webp)

---

## 个人框架与多项目隔离

![渐进式技术栈蓝图与偏好进化环](docs/images/blueprint-and-loop-v3.webp)

不知道怎么选架构时，内置 3 套可选渐进式蓝图（独立 SaaS / Web 应用 / 本地工具服务），按阶段解锁，先打通 1 条端到端最小可运行骨架再逐个叠加功能；以独立 SaaS 蓝图为例：

| 阶段 | 推荐组合 | 启用时机 |
| --- | --- | --- |
| **Stage 0 · 最小骨架** | GitHub · Codex / Claude Code / Cursor · Vercel · Supabase | 第 1 天打通 1 条端到端真链路并可部署 |
| **Stage 1 · 商业化** | Clerk / Supabase Auth · Stripe · Resend · Upstash Redis · Namecheap + Cloudflare DNS | 需要登录、收费、防刷或自定义域名 |
| **Stage 2 · 增长运维** | Supabase `pgvector` → Pinecone · PostHog · Sentry | 有真实流量与线上反馈 |

### 多文件夹与多 Agent 同时使用

| 关注点 | 工作方式 | 效果 |
| --- | --- | --- |
| **不同文件夹** | 每个项目自动绑定对应文件夹路径 | 打开哪个目录就自动续接哪个项目，不会建重或串库 |
| **不同技术栈** | 个人通用习惯全局生效，单项目技术栈仅对当前项目生效 | Next.js 项目和 Python 项目各自独立，互不干扰 |
| **多 Agent 协作** | 同一项目支持版本并发保护 | 两个工具同时改同一项目时不会互相静默覆盖进度 |
| **彻底分库（可选）** | 支持为敏感项目单独指定本地数据文件 | 物理上完全隔离，互不可见 |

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

### Round 2 · 智能分流

| 你的表达 | 系统处理 |
| --- | --- |
| 宽泛需求、中途想换技术栈、指代不清或高风险操作 | 先拦截盲目执行，用大白话问 1 个关键问题并给推荐方案 |
| 夹带红线/“顺便优化”、举例说明、修报错或发版上线 | 拆清边界并自动附带对应护栏、替代方案对比或上线前巡检 |
| 前文已明确目标与参数，或已被个人习惯覆盖 | 直接放行，零额外打扰 |

### Round 3 · 改口与交接

> 「单机限流先停掉，这版直接做租户级配额；不动登录鉴权照旧。」

![项目变更流程](docs/images/change-workflow-v2.webp)

- 原先的“单机限流”标为停止并提醒清理遗留代码，新增“租户级配额”与新版验收，既有红线自动延续到 `v2`。
- 新开会话时只加载当前待办、有效红线、个人偏好与最新验收，不被前面冗长试错对话拖慢；未验证的验收项保持未知，不靠口头宣称过关。

---

## 系统交互架构

![系统交互架构](docs/images/interaction-sequence-v2.webp)

---

## 快速开始

只需 3 步，约 2 分钟完成安装并接入你现有的 AI 编程工具。

### 1. 安装

先确保已安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)，下载并解压 **[IntentOS-MCP-1.0.0.zip](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v1.0.0/IntentOS-MCP-1.0.0.zip)**，在解压目录运行：

```sh
uv tool install --python 3.12 ./intentos_mcp-1.0.0-py3-none-any.whl
uv tool dir --bin
```

> 记住第二行输出的目录路径，里面的 `intentos-mcp`（Windows 为 `intentos-mcp.exe`）就是启动程序。

### 2. 接入你的 AI 工具

**方式 A · Codex CLI（一行命令）**

```sh
codex mcp add intentos -- "$(uv tool dir --bin)/intentos-mcp"
```

**方式 B · Cursor / Claude Code / 其他支持 MCP 的工具**

将下面配置加入工具的配置文件（把路径换成第 1 步得到的 `intentos-mcp` 绝对路径；如果工具支持 Skill，可将压缩包里的 `skills/intentos/SKILL.md` 一并放入）：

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

### 3. 新开会话测试一句

打开你的 AI 工具，直接发送：

> 请用 IntentOS 整理这条需求，先给我任务清单，别动代码。先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。要不要顺便把错误码统一重构一下？Redis 集群支持下个版本再做。

看到系统自动把你的话拆成 **当前任务 / 红线 / 待讨论 / 以后再做**，即接入成功。详细图文与 Windows 说明见 [安装指南](integrations/mcp/README.md)。

<details>
<summary>进阶与开发者参考（源码安装、CLI、HTTP 接口与底层能力清单）</summary>

#### 从源码本地运行（CLI / HTTP）

```sh
uv sync --frozen

# 查看个人偏好、渐进式蓝图或按目录绑定的项目
uv run intentos profile blueprints indie_saas
uv run intentos projects --workspace /path/to/your-repo

# 启动本地 OpenAPI 服务（http://127.0.0.1:8765/docs）
uv run intentos serve --port 8765
```

#### 按项目文件夹彻底分库（可选）

默认本机所有项目存放在 `~/.intentos/mcp.sqlite3`（按文件夹路径自动隔离）。如需为某个敏感项目单独存放数据文件，在配置里加上 `INTENTOS_DB` 即可：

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

#### 底层工具分组一览（共 11 个，接入后由 AI 自动按需调用）

- **单轮路由与澄清**：`dispatch`
- **偏好与蓝图**：`profile_read`、`profile_update`
- **按需工程审查**：`review_guide`（内置 14 套纯只读检查清单）
- **项目管理与验收**：`project_start`、`project_prepare`、`project_change`、`project_handoff`、`project_version`、`project_delivery`、`project_deliveries`

</details>

---

## 边界

- **本地优先**：数据仅保存在本机 SQLite，无需账号、无云端同步。
- **零执行权限**：不读写业务代码、不执行命令，所有改动与确认仍归属你和你的 AI 工具。
- **拒绝静默漂移**：未确认的想法不改基线，未确认的习惯不生效，未实测或假数据不标为通过。

---

## 许可协议

本项目采用 **[Apache-2.0 with Additional Conditions](LICENSE)**：个人学习、研究及组织内部研发工作流免费使用；未经书面商业授权，禁止将本项目及其衍生作品包装为付费商业产品或面向第三方提供收费托管 SaaS / MCP / API 服务，且不得移除版权与协议声明。
