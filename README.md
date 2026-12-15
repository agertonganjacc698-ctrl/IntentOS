<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.svg">
  <img alt="IntentOS" src="docs/images/logo-light.svg" width="320">
</picture>

<br />

<h3><strong>From a project idea to a tested first release</strong></h3>

<p>用日常语言说出想法，让 AI 先调研、评估，再按约定交付。</p>

<p>本地运行 · 需求可追溯 · 跨会话接手</p>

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
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v1.2.0"><img src="https://img.shields.io/github/v/release/agertonganjacc698-ctrl/IntentOS?style=flat&color=2563eb&label=Release" alt="Release"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-3776ab?style=flat" alt="Python 3.11+"></a>
  <a href="#原则与边界"><img src="https://img.shields.io/badge/Storage-Local%20SQLite-475569?style=flat" alt="Local SQLite"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache--2.0%20with%20conditions-d97706?style=flat" alt="License: Apache-2.0 with conditions"></a>
</p>

<p>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v1.2.0/IntentOS-MCP-1.2.0.zip"><img src="https://img.shields.io/badge/DOWNLOAD_v1.2.0-0F766E?style=for-the-badge&logo=github&logoColor=white" alt="Download v1.2.0"></a>
  <a href="#快速开始"><img src="https://img.shields.io/badge/QUICK_START-1E293B?style=for-the-badge&logo=terminal&logoColor=white" alt="Quick Start"></a>
  <a href="integrations/mcp/README.md"><img src="https://img.shields.io/badge/SETUP_GUIDE-2563EB?style=for-the-badge&logo=bookstack&logoColor=white" alt="Setup Guide"></a>
</p>

</div>

<br />

![IntentOS Workflow](integrations/mcp/assets/workflow-v2.webp)

---

## 项目概况

**IntentOS** 通过本地 MCP 服务接入 Codex、Cursor、Claude Code、DSH 等 AI 工具。你说出目标和限制，接入的 AI 负责查资料、写代码、跑测试。IntentOS 将原话、首版任务和验收证据按版本保存在本机。

**[v1.2.0 · 许愿做项目](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v1.2.0)**

> 帮我做个给花店用的补货工具，输入现存和目标数量就能看到每种花还缺多少。首版不要登录，发邮件以后再做。先调研和评估，再动手。

| 项目环节 | 花店这次要解决的问题 |
| --- | --- |
| 调研 | 查看现有盘点单，核对每种花的现存数量和目标数量。 |
| 评估 | 比较表格和本地页面的录入方式，定下首版范围和验收条件。 |
| 实施 | 首版只做补货计算，免登录。发邮件单列为延期事项。 |
| 验收 | 例如玫瑰现有 3 枝、目标 8 枝，应补 5 枝。库存达到或超过目标，应补 0 枝。 |

只说“要是有个工具能合并几家店的缺货单就好了”，AI 会先研究可行性。加上“等我确认方案后再开发”，流程停在方案阶段。说“导出功能等我签字后再做”，可先做补货计算。

---

## 适用场景

<table>
  <tr>
    <td width="50%" valign="top">
      <strong>第一次做产品的店主和创作者</strong><br /><br />
      拿一份现有表格，说明每天最费时的环节。AI 先查清数据和操作习惯，给出可以亲手验证的首版方案。
    </td>
    <td width="50%" valign="top">
      <strong>边用边改的独立开发者</strong><br /><br />
      试用后想加新功能，可以把想法留到下一版。确认变更时，同步更新任务和验收条件。
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <strong>需要持续迭代的小团队</strong><br /><br />
      新会话可以查看当前待办、限制和最近的验收证据。同一版任务连续两次明确失败时，交接包会提醒先复现问题。
    </td>
    <td width="50%" valign="top">
      <strong>同时维护多个项目的工程师</strong><br /><br />
      按工作目录查找项目。多个 AI 工具连接同一份本地数据库，就能接续同一个项目。
    </td>
  </tr>
</table>

---

## 核心优势

- **按原话决定下一步**。明确的小改动直接交给 AI。目标缺少关键信息时，先问一个影响交付的问题。
- **先评估，再建项**。对要求实施的新项目，IntentOS 校验调研来源与发现、可行性、方案理由、首版范围、验收条件和意图版本。AI 负责核实材料和结论。
- **把验收留给可复查的结果**。每项验收都能记录实际操作和证据。未测项保留为未知，旧版结果归原版本。
- **精简界面和代码**。提交文本后，检查器标出重复引导、照抄按钮或函数调用的注释，并给出行号和修改建议。错误恢复提示、无障碍名称和实现原因值得保留。

---

## 快速开始

### 1. 安装

需提前安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)。下载并解压 [IntentOS-MCP-1.2.0.zip](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v1.2.0/IntentOS-MCP-1.2.0.zip)，在解压目录运行以下命令。

```sh
uv tool install --python 3.12 ./intentos_mcp-1.2.0-py3-none-any.whl
uv tool dir --bin
```

第二行输出的目录下即为启动程序 `intentos-mcp`（Windows 为 `intentos-mcp.exe`）。

### 2. 接入你的 AI 工具

**Codex CLI**

```sh
codex mcp add intentos -- "$(uv tool dir --bin)/intentos-mcp"
```

**Cursor / Claude Code / 其他兼容工具**

将以下配置加入工具配置文件，把 `command` 换成第 1 步得到的 `intentos-mcp` 绝对路径。支持 Skill 的工具可同时加载包内的 `skills/intentos/SKILL.md`。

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

在已连接 IntentOS 的会话里试试这句。

> 帮我做个给花店用的补货工具，输入现存和目标数量就能看到每种花还缺多少。首版不要登录，发邮件以后再做。先看方案，等我确认后再开发。

在工具记录中查看 `dispatch`。这次先看方案，确认后再发“确认，开始做吧”。[接入说明](integrations/mcp/README.md) 包含 Windows 配置、调研样例和建项参数。

---

## 实际工作方式

### 1. 把一句话拆成任务和限制

![Intent Decomposition](docs/images/intent-decomposition-v2.webp)

以上面的补货项目为例，首版交接可以整理成这样。

```text
目标    算出每种花要补多少枝
输入    现存数量、目标数量
限制    首版免登录
延期    发邮件
验收    库存不足时列出差额，库存充足时显示 0
```

### 2. 改需求时，任务和验收一起变

> 加一项，按缺货数量从高到低排。相同数量按原顺序显示。

![项目变更流程](docs/images/change-workflow-v2.webp)

AI 先核对影响，再根据确认的变更保留原计算任务，增加排序任务和对应验收。下一位接手的人可以从当前版本查看任务、限制和已完成的工作。

![核心能力全景](docs/images/capability-mindmap-v3.webp)

---

## 技术栈蓝图与多项目

![渐进式技术栈蓝图与偏好进化环](docs/images/blueprint-and-loop-v3.webp)

### 渐进式技术栈蓝图

提供独立 SaaS、现代 Web 应用、本地工具服务 3 套可选蓝图。下表以独立 SaaS 为例，按需求选择组件。

| 阶段 | 独立 SaaS 参考组合 | 启用时机 |
| --- | --- | --- |
| **Stage 0** | GitHub · Codex / Claude Code / Cursor · Vercel · Supabase | 先打通一条端到端核心链路并可部署 |
| **Stage 1** | Clerk / Supabase Auth · Stripe · Resend · Upstash Redis · Cloudflare DNS | 需要登录、计费、防刷或自定义域名 |
| **Stage 2** | Supabase `pgvector` → Pinecone · PostHog · Sentry | 有真实流量与线上观测需求 |

### 多文件夹与系统交互

建项时用 `workspace_root` 绑定目录。个人偏好可以跨项目使用，单个项目的技术选型独立保存。需要分库时，为每个服务配置单独的 `INTENTOS_DB`。

![系统交互架构](docs/images/interaction-sequence-v2.webp)

---

## 常见问题

<details>
<summary>谁执行代码修改和终端命令？</summary>

接入的 AI 工具使用你授予的权限完成操作。IntentOS 提供任务、限制和验收记录。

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

MCP 默认使用 `~/.intentos/mcp.sqlite3`。以下配置为项目指定独立数据库。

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

#### 11 个 MCP 工具

- **路由与澄清**　`dispatch`
- **偏好与蓝图**　`profile_read`、`profile_update`
- **按需审查**　`review_guide`（内置 14 套只读检查清单）
- **项目与验收**　`project_start`、`project_prepare`、`project_change`、`project_handoff`、`project_version`、`project_delivery`、`project_deliveries`

</details>

---

## 原则与边界

项目记录写入本机 SQLite。宿主按现有权限执行任务，偏好经你确认后生效。验收时分别记录实测结果、模拟样例与待验证项。

## 许可协议

采用 **[Apache-2.0 with Additional Conditions](LICENSE)**。个人学习、研究、非营利项目及组织内部研发工作流可免费使用。销售本项目或衍生产品、提供面向第三方的收费托管服务须事先取得书面商业授权。请保留版权、协议与署名声明。
