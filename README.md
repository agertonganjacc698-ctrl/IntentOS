<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg">
  <img alt="IntentOS" src="docs/images/logo-light.svg" width="320">
</picture>

<br />

<h3><strong>Keep AI coding projects on track, from first prompt to production</strong></h3>

<p>Local-first · Zero execution hijacking · Every requirement and change traceable.</p>

<p>装在你电脑本地的 AI 编程协作层：开工前对齐方案，构建中守住边界，多项目按目录独立管理。</p>

<p>
  <strong><a href="#intentos-做什么">定位</a></strong> &nbsp;·&nbsp;
  <strong><a href="#快速开始">快速开始</a></strong> &nbsp;·&nbsp;
  <strong><a href="#实际工作方式">工作方式</a></strong> &nbsp;·&nbsp;
  <strong><a href="#技术栈蓝图与多项目">蓝图与隔离</a></strong> &nbsp;·&nbsp;
  <strong><a href="#常见问题">FAQ</a></strong>
</p>

<p>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/stargazers"><img src="https://img.shields.io/github/stars/agertonganjacc698-ctrl/IntentOS?style=flat&color=0f766e&label=Stars" alt="GitHub Stars"></a>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v1.0.0"><img src="https://img.shields.io/github/v/release/agertonganjacc698-ctrl/IntentOS?style=flat&color=2563eb&label=Release" alt="Release"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-3776ab?style=flat" alt="Python 3.11+"></a>
  <a href="#原则与边界"><img src="https://img.shields.io/badge/Storage-Local%20SQLite-475569?style=flat" alt="Local SQLite"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache--2.0%20with%20conditions-d97706?style=flat" alt="License: Apache-2.0 with conditions"></a>
</p>

<p>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v1.0.0/IntentOS-MCP-1.0.0.zip"><img src="https://img.shields.io/badge/DOWNLOAD_v1.0.0-0F766E?style=for-the-badge&logo=github&logoColor=white" alt="Download v1.0.0"></a>
  <a href="#快速开始"><img src="https://img.shields.io/badge/QUICK_START-1E293B?style=for-the-badge&logo=terminal&logoColor=white" alt="Quick Start"></a>
  <a href="integrations/mcp/README.md"><img src="https://img.shields.io/badge/SETUP_GUIDE-2563EB?style=for-the-badge&logo=bookstack&logoColor=white" alt="Setup Guide"></a>
</p>

</div>

<br />

![IntentOS Workflow](integrations/mcp/assets/workflow-v2.webp)

---

## IntentOS 做什么

用 AI 写项目，前两天通常很快。难的是往后推——需求改了几轮、对话变长、中途看到更好的框架想换掉，代码越改越重，改一处坏两处，最后本地能跑却上不了线。

**IntentOS** 运行在你的本机后台，配合 **Cursor、Claude Code、Codex、DSH** 等现有工具一起工作。它不替代原工具，也不接管代码读写与终端权限，只在关键节点替你把关：

<table>
  <tr>
    <td width="50%" valign="top">
      <strong>开工前 · 对齐目标与方案</strong><br /><br />
      需求太宽泛时，用日常语言先确认首版范围和不做清单；动手前主动对比更省心的主流替代方案，避免写到一半才发现选错了路。
    </td>
    <td width="50%" valign="top">
      <strong>构建中 · 守住边界与节奏</strong><br /><br />
      一句话里的任务、红线、顺带想法自动拆清。先打通一条最小可运行链路，再逐个叠加功能；中途想盲目换栈或修 Bug 陷入死循环时主动叫停。
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong>上线前 · 实测与静默体检</strong><br /><br />
      修报错须定位根因并实测，禁止拿假数据冒充真实功能通过。进入发布或部署节点时静默排查密钥、本地写死地址、权限规则与生产构建，平时小改动零打扰。
    </td>
    <td width="50%" valign="top">
      <strong>多项目 · 按目录隔离与习惯复用</strong><br /><br />
      每个项目自动绑定到具体文件夹，新开会话或切换 AI 工具打开目录即可干净续接。个人通用习惯跨项目复用，单项目技术栈彼此独立。
    </td>
  </tr>
</table>

---

## 快速开始

### 1. 安装

需先安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)。下载并解压 [IntentOS-MCP-1.0.0.zip](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v1.0.0/IntentOS-MCP-1.0.0.zip)，在解压目录执行：

```sh
uv tool install --python 3.12 ./intentos_mcp-1.0.0-py3-none-any.whl
uv tool dir --bin
```

第二行输出的目录下会生成 `intentos-mcp`（Windows 为 `intentos-mcp.exe`）。

### 2. 接入 AI 工具

**Codex CLI**

```sh
codex mcp add intentos -- "$(uv tool dir --bin)/intentos-mcp"
```

**Cursor / Claude Code / 其他兼容客户端**

将以下配置加入客户端配置文件（路径替换为第 1 步得到的 `intentos-mcp` 绝对路径；支持 Skill 的客户端可一并放入包内的 `skills/intentos/SKILL.md`）：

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

### 3. 验证

新开一次对话，直接发送：

```text
请用 IntentOS 整理这条需求，先给我任务清单，别动代码。先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。要不要顺便把错误码统一重构一下？Redis 集群支持下个版本再做。
```

返回按「任务 / 限制 / 待讨论 / 延期项」拆好的清单即配置生效。完整图文与 Windows 说明见 [integrations/mcp/README.md](integrations/mcp/README.md)。

---

## 实际工作方式

### 1. 把一句口语拆成可追溯的边界

你照常说话，IntentOS 把当前行动、不能碰的范围、顺带的想法和以后再做的事拆开，每条都锚定到原话。

![Intent Decomposition](docs/images/intent-decomposition-v2.webp)

```text
v1  任务交接
  U1.1  当前优先项 · 先把 /api/export 加上每分钟限流
  U1.2  限制       · 别动现有的登录鉴权逻辑
  U1.3  待讨论     · 要不要顺便把错误码统一重构一下
  U1.4  延期项     · Redis 集群支持下个版本再做
```

清晰的日常小改动直接放行，不增加额外对话；遇到以下情况才会介入：

| 场景 | 直接对话常见后果 | 接入 IntentOS 后 |
| --- | --- | --- |
| 宽泛建项目或点名冷门自研做法 | 未经比较直接开写，或交付难以扩展的演示玩具 | 先问 1 个关键问题定清首版范围，并对比主流替代方案 |
| 中途刷到新框架要求替换 | 照单全收半路换栈，新旧依赖混杂导致返工 | 先核实当前方案是否真的卡死、算清迁移代价，默认把新灵感留给下一版 |
| 同一问题反复修几轮仍报错 | 在冗长上下文中叠补丁，改一处坏两处 | 触发熔断提醒，先留检查点定位根因，再开干净新会话续接 |
| 报错修复与模拟数据 | 吞错敷衍，或拿假数组冒充真实接口已跑通 | 要求根因修复与实测结果，严格区分模拟数据与真实链路 |
| 公开发布或部署上线 | 漏掉密钥暴露、硬编码本地地址、数据库权限或构建报错 | 仅在里程碑静默巡检并报告真实存在的 1–3 个阻塞缺口 |

### 2. 中途改口，红线与进度不丢

> 「单机限流先停掉，这版直接做租户级配额；不动登录鉴权照旧。」

![项目变更流程](docs/images/change-workflow-v2.webp)

- 原任务标记为**已停止**并提醒清理遗留死代码，新增任务与新版验收同步生成，既有红线自动延续至 `v2`。
- 对话变长后随时可以开新会话，只读取浓缩后的当前待办、有效红线与最新验收，不被前面已经作废的试错记录干扰。

![核心能力全景](docs/images/capability-mindmap-v3.webp)

---

## 技术栈蓝图与多项目

![渐进式技术栈蓝图与偏好进化环](docs/images/blueprint-and-loop-v3.webp)

### 渐进式技术栈蓝图

内置 3 套可选参考蓝图（独立 SaaS / 现代 Web 应用 / 本地工具服务），不强绑定。首版只启用最小核心，先跑通一条端到端真链路，有真实需求再按阶段接入后续服务：

| 阶段 | 独立 SaaS 参考组合 | 启用时机 |
| --- | --- | --- |
| **Stage 0** | GitHub · Codex / Claude Code / Cursor · Vercel · Supabase | 先打通一条端到端核心链路并可部署 |
| **Stage 1** | Clerk / Supabase Auth · Stripe · Resend · Upstash Redis · Cloudflare DNS | 需要登录、计费、防刷或自定义域名 |
| **Stage 2** | Supabase `pgvector` → Pinecone · PostHog · Sentry | 有真实流量与线上观测需求 |

### 多文件夹与多工具协同

- **按目录隔离**：每个项目绑定到对应的文件夹路径。同时维护多个仓库，或在同一个文件夹里切换不同 AI 工具，都会自动匹配对应项目，不会建重或串库。
- **偏好分层**：通用工作习惯全局生效，具体项目的技术栈约定只留在当前项目内；改口时旧规则自动失效。
- **并发与分库**：同一文件夹多工具协作具备版本冲突保护；敏感项目也可以单独指定本地数据文件，做到物理分库。

![系统交互架构](docs/images/interaction-sequence-v2.webp)

---

## 常见问题

<details>
<summary>会替代我原来的 Cursor / Claude Code / Codex 吗？</summary>

不会。代码读写、终端命令与最终确认仍完全归属你和原工具，IntentOS 只在后台提供需求对齐、变更追踪与工程护栏。

</details>

<details>
<summary>日常改个样式或小 Bug，会每轮都盘问我吗？</summary>

不会。目标明确的小改动直接放行；仅在范围过宽、中途换栈、高风险操作或发布上线节点才会介入。

</details>

<details>
<summary>代码和对话会上传到云端吗？</summary>

不会。数据仅保存在本机 SQLite 文件中，无需账号，无云端同步与遥测。

</details>

<details>
<summary>进阶与开发者参考（源码运行、CLI、HTTP 接口、独立分库与底层能力）</summary>

#### 源码运行

```sh
uv sync --frozen

# 查看可选技术栈蓝图或按目录列出本机项目
uv run intentos profile blueprints indie_saas
uv run intentos projects --workspace /path/to/your-repo

# 启动本地 HTTP 服务（OpenAPI 文档：http://127.0.0.1:8765/docs）
uv run intentos serve --port 8765
```

#### 按文件夹指定独立数据库

默认存储于 `~/.intentos/mcp.sqlite3`（按文件夹路径隔离）。如需物理分库，在配置中传入 `INTENTOS_DB`：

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

#### 底层工具分组（共 11 个，由宿主按需自动调用）

- **路由与澄清**：`dispatch`
- **偏好与蓝图**：`profile_read`、`profile_update`
- **按需审查**：`review_guide`（内置 14 套只读检查清单）
- **项目与验收**：`project_start`、`project_prepare`、`project_change`、`project_handoff`、`project_version`、`project_delivery`、`project_deliveries`

</details>

---

## 原则与边界

- **本地优先**：所有数据仅保存在本机 SQLite，跨工具复用仅限同一台电脑。
- **零执行权限**：不触碰业务代码、不执行命令，只输出结构化对齐结果与检查提示。
- **可追溯**：未确认的想法不改基线，未确认的偏好不生效，未实测或模拟数据不标为通过。

## 许可协议

采用 **[Apache-2.0 with Additional Conditions](LICENSE)**：个人学习、研究及组织内部研发工作流免费使用；未经书面商业授权，禁止将本项目及其衍生作品包装为付费商业产品或面向第三方提供收费托管服务，且不得移除版权与协议声明。
