<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg">
  <img alt="IntentOS" src="docs/images/logo-light.svg" width="320">
</picture>

<br />

<h3><strong>Keep AI coding projects on track, from first prompt to production</strong></h3>

<p>Local-first · Zero execution hijacking · Every requirement and change traceable.</p>

<p>运行在本机的 AI 编程协作控制层：开工前对齐方案，构建中守住边界，多项目按目录独立演进。</p>

<p>
  <strong><a href="#项目概况">项目概况</a></strong> &nbsp;·&nbsp;
  <strong><a href="#适用场景">适用场景</a></strong> &nbsp;·&nbsp;
  <strong><a href="#核心优势">核心优势</a></strong> &nbsp;·&nbsp;
  <strong><a href="#快速开始">快速开始</a></strong> &nbsp;·&nbsp;
  <strong><a href="#实际工作方式">工作方式</a></strong> &nbsp;·&nbsp;
  <strong><a href="#技术栈蓝图与多项目">蓝图与隔离</a></strong>
</p>

<p>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/stargazers"><img src="https://img.shields.io/github/stars/agertonganjacc698-ctrl/IntentOS?style=flat&color=0f766e&label=Stars" alt="GitHub Stars"></a>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v1.1.0"><img src="https://img.shields.io/github/v/release/agertonganjacc698-ctrl/IntentOS?style=flat&color=2563eb&label=Release" alt="Release"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-3776ab?style=flat" alt="Python 3.11+"></a>
  <a href="#原则与边界"><img src="https://img.shields.io/badge/Storage-Local%20SQLite-475569?style=flat" alt="Local SQLite"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache--2.0%20with%20conditions-d97706?style=flat" alt="License: Apache-2.0 with conditions"></a>
</p>

<p>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v1.1.0/IntentOS-MCP-1.1.0.zip"><img src="https://img.shields.io/badge/DOWNLOAD_v1.1.0-0F766E?style=for-the-badge&logo=github&logoColor=white" alt="Download v1.1.0"></a>
  <a href="#快速开始"><img src="https://img.shields.io/badge/QUICK_START-1E293B?style=for-the-badge&logo=terminal&logoColor=white" alt="Quick Start"></a>
  <a href="integrations/mcp/README.md"><img src="https://img.shields.io/badge/SETUP_GUIDE-2563EB?style=for-the-badge&logo=bookstack&logoColor=white" alt="Setup Guide"></a>
</p>

</div>

<br />

![IntentOS Workflow](integrations/mcp/assets/workflow-v2.webp)

---

## 项目概况

**[v1.1.0 更新](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v1.1.0)** · 说“先检查日志，然后清空数据库”时，可以先交接日志检查，清空操作单独等你确认。说“取消”只撤回对应请求。新要求漏派、只读范围冲突或验收值类型错误时，系统会指出具体问题。

**IntentOS** 是一套运行在本地的 AI 编程协作控制层，直接接入 **Cursor、Claude Code、Codex、DSH** 等现有工具使用。

用 AI 写代码，起手很快，难的是把项目稳稳推到可上线——需求改过几轮、对话变长、中途看到新框架想替换，代码很容易越改越重，最后本地能跑却上不了线。IntentOS 位于你和 AI 工具之间，把模糊的口语表达转成可追溯的版本基线，在开工前把关方案、构建中守住边界与节奏、上线前完成静默体检，并按文件夹隔离多个项目。

<table>
  <tr>
    <td width="33%" valign="top">
      <strong>本地运行</strong><br /><br />
      任务、版本与偏好保存在本机 SQLite。使用本地规则时无需模型账号。
    </td>
    <td width="33%" valign="top">
      <strong>零权限接管</strong><br /><br />
      不替代现有 AI 工具，不直接读写代码或执行命令，改动与确认权完全归你。
    </td>
    <td width="33%" valign="top">
      <strong>全周期可追溯</strong><br /><br />
      每项任务、红线与验收条件都锚定到原话和具体版本，随时可新开干净会话续接。
    </td>
  </tr>
</table>

---

## 适用场景

<table>
  <tr>
    <td width="50%" valign="top">
      <strong>从零构建完整产品</strong><br /><br />
      有清晰想法，但不熟悉技术选型或架构拆分，担心 AI 做成无法扩展的演示玩具。开工前先用大白话定清首版范围与不做清单，并主动对比更省心的主流方案再动工。
    </td>
    <td width="50%" valign="top">
      <strong>边做边学，想法持续变化</strong><br /><br />
      构建途中看到更火的新框架或参考项目，容易一时冲动半路换栈、硬塞功能。系统会先核实当前方案是否真的受阻并算清迁移代价，默认把新灵感留给下一版，守住当前主线。
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong>多轮迭代与复杂排错</strong><br /><br />
      项目做到中后期对话很长，AI 容易遗忘前期约定、改一处坏两处，甚至用假数据或吞掉报错糊弄过关。IntentOS 支持随时凭浓缩交接包开新会话，同一代任务连续两次出现明确失败时会提醒你先复现问题。
    </td>
    <td width="50%" valign="top">
      <strong>多文件夹项目与跨工具切换</strong><br /><br />
      本机同时维护多个不同技术栈的目录，或在 Cursor、Claude Code、Codex 之间来回切换。建项时可将项目绑定到所在文件夹，通用个人习惯全局生效，单项目技术栈彼此独立。
    </td>
  </tr>
</table>

---

## 核心优势

<table>
  <tr>
    <td width="50%" valign="top">
      <strong>不懂术语，也能对齐工程标准</strong><br /><br />
      关键前提缺失时只问 1 个最影响结果的问题，并附带推荐方案；日常明确的小改动直接放行，不拖慢节奏。
    </td>
    <td width="50%" valign="top">
      <strong>敢于提醒与叫停，不盲目迎合</strong><br /><br />
      发现方案存在缺陷、中途盲目换栈或正在层层叠补丁时，先给出代价对比与更简洁的替代路径，由你拍板后再动手。
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong>一句话拆清红线，防止代码漂移</strong><br /><br />
      把同一句话里的当前任务、不能碰的模块、顺带想法和延期项分开记录，避免 AI 借“顺便优化”大改无关文件。
    </td>
    <td width="50%" valign="top">
      <strong>实测验收与上线前静默体检</strong><br /><br />
      修报错查根因、禁吞错，明确区分模拟数据与真实链路；发布或部署前提示执行工具核查密钥、权限规则与生产构建。
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong>按目录隔离，习惯越用越顺手</strong><br /><br />
      多文件夹项目自动识别、版本并发防覆写；经你确认的习惯沉淀在本机，切换不同 AI 工具照样生效，改口时旧规自动失效。
    </td>
    <td width="50%" valign="top">
      <strong>轻量开放，不绑定任何模型或客户端</strong><br /><br />
      装一次即可接入主流 AI 编程工具，也提供本地 CLI 与 HTTP 接口，无厂商锁定，数据完全留在自己手里。
    </td>
  </tr>
</table>

<br />

| 常见痛点 | 直接对话 | 接入 IntentOS |
| --- | --- | --- |
| 从零做项目或点名某项技术 | 未经比较直接开写，或交付难以维护的简化版本 | 先确认首版范围，开工前主动对比主流替代方案 |
| 中途看到新技术想替换 | 照单全收半路拆地基，新旧代码混杂返工 | 先核实旧方案是否受阻与迁移代价，默认把新灵感留给下一版 |
| 对话变长、改一处坏两处 | 遗忘红线并在污染上下文里叠补丁 | 逐个功能推进、连续两次明确失败时提醒、随时新开干净会话续接 |
| 报错修复与模拟数据 | 吞错敷衍，或拿假数组冒充真实接口已跑通 | 要求根因修复与实测证据，严格区分模拟数据与真实链路 |
| 发版部署与多项目并行 | 漏掉密钥、数据库权限规则，或多个目录互相串味 | 关键里程碑静默体检；按文件夹绑定项目，规则分层隔离 |

---

## 快速开始

### 1. 安装

需提前安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)。下载并解压 [IntentOS-MCP-1.1.0.zip](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v1.1.0/IntentOS-MCP-1.1.0.zip)，在解压目录运行：

```sh
uv tool install --python 3.12 ./intentos_mcp-1.1.0-py3-none-any.whl
uv tool dir --bin
```

第二行输出的目录下即为启动程序 `intentos-mcp`（Windows 为 `intentos-mcp.exe`）。

### 2. 接入你的 AI 工具

**Codex CLI**

```sh
codex mcp add intentos -- "$(uv tool dir --bin)/intentos-mcp"
```

**Cursor / Claude Code / 其他兼容工具**

将以下配置加入工具配置文件（路径替换为第 1 步得到的 `intentos-mcp` 绝对路径；支持 Skill 的工具可一并放入包内的 `skills/intentos/SKILL.md`）：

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

新开一次会话，发送：

```text
请用 IntentOS 整理这条需求，先给我任务清单，别动代码。先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。要不要顺便把错误码统一重构一下？Redis 集群支持下个版本再做。
```

返回按「任务 / 限制 / 待讨论 / 延期项」拆清的清单即接入成功。完整图文与 Windows 说明见 [integrations/mcp/README.md](integrations/mcp/README.md)。

---

## 实际工作方式

### 1. 拆解边界，锚定原话

你照常使用自然语言表达，IntentOS 将当前任务、红线、待确认想法与延期项拆分清晰，避免执行阶段擅自扩写。

![Intent Decomposition](docs/images/intent-decomposition-v2.webp)

```text
v1  任务交接
  U1.1  当前优先项 · 先把 /api/export 加上每分钟限流
  U1.2  限制       · 别动现有的登录鉴权逻辑
  U1.3  待讨论     · 要不要顺便把错误码统一重构一下
  U1.4  延期项     · Redis 集群支持下个版本再做
```

### 2. 中途改口，红线与进度同步升级

> 「单机限流先停掉，这版直接做租户级配额；不动登录鉴权照旧。」

![项目变更流程](docs/images/change-workflow-v2.webp)

- 原任务标为**已停止**并提醒清理遗留死代码，新增任务与新版验收同步建立，既有红线自动延续至 `v2`。
- 会话过长时随时开新窗口续接，只加载当前待办、有效红线与最新验收；旧版迟交按原版本留档，未实测条件保持未知。

![核心能力全景](docs/images/capability-mindmap-v3.webp)

---

## 技术栈蓝图与多项目

![渐进式技术栈蓝图与偏好进化环](docs/images/blueprint-and-loop-v3.webp)

### 渐进式技术栈蓝图

内置 3 套可选参考蓝图（独立 SaaS / 现代 Web 应用 / 本地工具服务），不强绑定。首版只启用最小核心，先跑通一条端到端真链路，有真实需求再按阶段解锁后续组件：

| 阶段 | 独立 SaaS 参考组合 | 启用时机 |
| --- | --- | --- |
| **Stage 0** | GitHub · Codex / Claude Code / Cursor · Vercel · Supabase | 先打通一条端到端核心链路并可部署 |
| **Stage 1** | Clerk / Supabase Auth · Stripe · Resend · Upstash Redis · Cloudflare DNS | 需要登录、计费、防刷或自定义域名 |
| **Stage 2** | Supabase `pgvector` → Pinecone · PostHog · Sentry | 有真实流量与线上观测需求 |

### 多文件夹与系统交互

建项时通过 `workspace_root` 指定项目目录，通用习惯与单项目规则分层存放；同一目录多工具协作具备版本并发保护，敏感项目也可按目录指定独立本地数据文件。

![系统交互架构](docs/images/interaction-sequence-v2.webp)

---

## 常见问题

<details>
<summary>会替代我原来的 Cursor / Claude Code / Codex 吗？</summary>

不会。代码读写、终端命令与最终确认仍完全归属你和原工具，IntentOS 只在后台提供需求对齐、变更追踪与工程护栏。

</details>

<details>
<summary>日常改个样式或小 Bug，会每轮都追问我吗？</summary>

不会。目标明确的小改动直接放行；仅在范围过宽、中途换栈、高风险操作或发布上线节点才会介入。

</details>

<details>
<summary>代码和对话记录会上传到云端吗？</summary>

IntentOS 将项目与偏好保存在本机 SQLite。使用本地规则时，分流无需模型请求。选择外部模型转译时，原话和所选上下文会发给配置的模型服务。接入的 AI 工具按其自身设置处理对话与代码。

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

- **本地优先**：项目记录保存在本机 SQLite。多个工具指向同一份工作库即可接续。
- **零执行权限**：不触碰业务代码、不执行命令，只输出结构化对齐结果与检查提示。
- **可追溯**：未确认的想法不改基线，未确认的偏好不生效，未实测或模拟数据不标为通过。

## 许可协议

采用 **[Apache-2.0 with Additional Conditions](LICENSE)**：个人学习、研究及组织内部研发工作流免费使用；未经书面商业授权，禁止将本项目及其衍生作品包装为付费商业产品或面向第三方提供收费托管服务，且不得移除版权与协议声明。
