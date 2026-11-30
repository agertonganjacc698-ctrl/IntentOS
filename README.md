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
  <strong><a href="#为什么需要-intentos">为什么需要</a></strong> &nbsp;·&nbsp;
  <strong><a href="#快速开始">快速开始</a></strong> &nbsp;·&nbsp;
  <strong><a href="#核心功能详解">核心功能</a></strong> &nbsp;·&nbsp;
  <strong><a href="#实战演示">实战演示</a></strong> &nbsp;·&nbsp;
  <strong><a href="#个人框架与多项目隔离">框架与隔离</a></strong> &nbsp;·&nbsp;
  <strong><a href="#常见问题">FAQ</a></strong>
</p>

<p>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/stargazers"><img src="https://img.shields.io/github/stars/agertonganjacc698-ctrl/IntentOS?style=flat&color=0f766e&label=Stars" alt="GitHub Stars"></a>
  <a href="https://github.com/agertonganjacc698-ctrl/IntentOS/releases/tag/v1.0.0"><img src="https://img.shields.io/github/v/release/agertonganjacc698-ctrl/IntentOS?style=flat&color=2563eb&label=Release" alt="Release"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-3776ab?style=flat" alt="Python 3.11+"></a>
  <a href="#使用边界"><img src="https://img.shields.io/badge/Storage-Local%20SQLite-475569?style=flat" alt="Local SQLite"></a>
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

## 为什么需要 IntentOS

如果你用 **Cursor、Claude Code、Codex** 等 AI 工具从零做过项目，大概率遇到过这四个“烂尾瞬间”：

1. **开工没把关，做到一半才后悔** — 随口说了一个想法或技术，AI 二话不说直接开写，既没告诉你其实有更省坑的主流替代方案，也没问清是要“演示玩具”还是“可上线工程”。
2. **边学边改，半路换栈彻底失控** — 中途刷到更火的新框架或开源项目，让 AI“换成这个 / 把它加上”，AI 从不拒绝、照单全收，结果新旧代码混在一堆，越改越重。
3. **改一个坏两个，陷入修 Bug 死循环** — 对话聊到几十轮后 AI 开始失忆，忘掉前面定好的红线，顺手改坏无关模块，或者用吞掉报错、假数据来“假装跑通”。
4. **本地看着挺好，上线处处是坑** — 临门一脚才发现写死了本地地址、把密钥放进了前端、数据库没设权限规则，或者根本没跑过真实构建。

**IntentOS 是什么？**
它是一个装在你电脑本地的**轻量防失控层**，直接配合你现有的 AI 编程工具使用。它**不替代你的 AI 工具，也不接管文件读写与命令执行权**，而是帮你把“开工选型 → 拆分红线 → 稳步构建 → 中途刹车 → 上线体检 → 多项目隔离”变成一套自动运转的护栏，让小白也能把项目从第一天稳稳做到可上线。

---

## 快速开始

只需 3 步，直接装到本机即可配合现有 AI 工具使用。

### 1. 安装到本地

提前安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)，下载并解压 **[IntentOS-MCP-1.0.0.zip](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v1.0.0/IntentOS-MCP-1.0.0.zip)**，在解压目录运行：

```sh
uv tool install --python 3.12 ./intentos_mcp-1.0.0-py3-none-any.whl
uv tool dir --bin
```

> 记下第二行输出的路径，里面的 `intentos-mcp`（Windows 为 `intentos-mcp.exe`）就是本地启动程序。

### 2. 接入你的 AI 工具

**Codex CLI（一行完成）**

```sh
codex mcp add intentos -- "$(uv tool dir --bin)/intentos-mcp"
```

**Cursor / Claude Code / 其他兼容工具**

把下面片段加入工具的配置里（将路径替换为第 1 步得到的 `intentos-mcp` 绝对路径；如果工具支持 Skill，可把压缩包内的 `skills/intentos/SKILL.md` 一并放入）：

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

### 3. 新开会话试一句

打开你的 AI 工具，直接发这段话验证：

> 请用 IntentOS 整理这条需求，先给我任务清单，别动代码。先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。要不要顺便把错误码统一重构一下？Redis 集群支持下个版本再做。

看到系统把你的原话自动拆成 **当前任务 / 必须保留的红线 / 待确认想法 / 以后再做**，即接入完成。Windows 与更多客户端图文步骤见 [安装指南](integrations/mcp/README.md)。

---

## 核心功能详解

IntentOS 把最容易让项目失控的五个环节，拆成了直观、不打扰日常工作的保护机制：

### 1. 开工前先对齐，并主动推荐更省坑的方案（Day 0）

- **大白话问清关键前提**：遇到宽泛需求（如“做个类似小红书的应用”“加个支付”“把页面弄高级点”），不会丢一堆技术术语考你，而是先用日常语言问 **1 个最关键的问题**并附带推荐默认方案，先定好“首版做什么、明确不做什么”。
- **先对比替代方案再写代码**：哪怕你已经点名了某项技术（例如“用某框架手写一套登录”），只要存在明显更省坑、更易上线的主流现成替代方案，AI 会先简明对比 2–3 个选项与推荐理由，让你一次选对，减少做到一半推倒重来。

> **例**：你说「帮我用 Flask 手写用户登录和后台，做个知识库网站」
> - **普通 AI**：直接开始生成几十个手写登录和加密文件，后续部署与安全隐患全留给你。
> - **接入 IntentOS**：先提醒托管登录与全栈方案的维护差距，给出 2–3 个主流选项对比并确认首版最小闭环，拍板后再动工。

### 2. 一句话拆清边界，改口不跑偏

- **自动拆解混杂表达**：你平时随口说的一句话往往混着多种意思，系统会自动拆成 **当前要做 / 红线不能动 / 待讨论想法 / 以后再做**，每条都精确对应你的原话。
- **隔离“顺便优化”的代码漂移**：句中夹带的“顺便把结构整理一下”会自动归入待确认区，不会让 AI 借机大改无关文件。
- **不把举例当死规则**：你说“比如像 A 这样”，系统会提炼背后的一类通用原则，而不是把单个例子写死成唯一规则。

### 3. 构建中防失控：中途换栈刹车 + 死循环熔断

- **按最小骨架与垂直切片推进**：拒绝一开始就横向铺满所有数据库表、接口和页面；先打通 1 条端到端最小可运行链路并验证构建，再逐个叠加完整功能。
- **中途“见新就换”主动刹车**：做项目途中刷到新框架、新开源项目让 AI“换成这个 / 把它加进来”时，AI 不再盲目迎合，而是先核实当前方案是否真的卡死、列出迁移代价与受影响模块，**默认建议先把首版跑通上线，把新灵感存进下一阶段清单**。
- **多次失败自动熔断 & 频繁变轨预警**：同一个任务反复修改多次仍未通过、或需求连续变轨而手头任务尚未闭环时，系统自动拉响预警，叫停“在污染上下文里继续叠补丁”，要求先保留检查点、定位根因或冻结首版范围，再开启干净新会话续接。

> **例**：做到一半你说「我刚看到一个很火的新框架，把现在项目全换成它吧」
> - **普通 AI**：「好的！」直接开始大规模替换，改坏既有功能并留下一堆废弃依赖。
> - **接入 IntentOS**：先叫停并说明当前方案是否够用、切换会牵动哪些已完成模块，建议先把新框架记入下一版实验清单，确认非换不可再开分支受控迁移。

### 4. 防假修复、真假数据透明与上线前体检

- **修报错禁敷衍**：遇到报错时强制先复现并定位根因，禁止用空异常捕获、忽略类型检查或写死特例来糊弄过关，修完必须附实测结果。
- **真假数据明确边界**：不允许用写死的模拟数组冒充“真实接口 / 数据库功能已通过验收”，交付证据明确标注哪些是真实链路、哪些仍未验证。
- **高风险与上线节点主动提醒**：平时小改动零打扰；一旦进入公开发布、上线部署、接支付或存用户敏感数据等关键节点，AI 会先静默检查仓库，只报告真实存在的 1–3 个高影响缺口（隐私泄露、许可合规、硬编码本地地址、前端暴露密钥、数据库权限规则缺失或生产构建未过），问你是否一并补齐。

### 5. 多文件夹严格隔离，习惯越用越懂你

- **按文件夹自动认领项目**：每个项目绑定到具体目录路径。同时维护 3 个不同文件夹，或在同一个文件夹里先用 Cursor、再切 Claude Code / 新开会话，都能自动找回对应进度，不会建重也不会串项目。
- **通用习惯与单项目规则分层**：个人通用工作红线跨项目复用，单个项目的技术栈约定只留在当前项目内；改口时旧习惯自动失效，不打架。

---

## 对比一览

| 场景 | 直接对话 / 常规提示词 | IntentOS v1.0.0 |
| --- | --- | --- |
| 从零搭项目 / 对标成熟产品 | 易做成一次性玩具实现，或未比较替代方案就盲目开写 | 先用大白话对齐目标与首版不做清单，开工前主动对比主流替代方案 |
| 中途见新换栈 / 灵感乱插 | 照单全收半路拆地基，新旧代码混在一起烂尾 | 主动刹车并列出迁移代价，默认先跑通首版、把新灵感留给下一阶段 |
| 改一个坏两个 / 修 Bug 死循环 | 在冗长对话里不断叠补丁，越改越重直到推倒重来 | 逐个完整功能推进 + 多次失败自动熔断 + 频繁变轨预警 + 新会话干净续接 |
| 报错修复与假数据幻觉 | 吞掉报错敷衍，或用假数据冒充真实功能已跑通 | 要求复现根因并实测，严格区分模拟数据与真实链路 |
| 交流误差（举例写死 / 过度注释） | 把“比如 A”硬编码成唯一规则；堆满多余标签与营销腔 | 提炼举例背后的通用原则；靠结构与层级自明，克制直接 |
| 高风险操作与上线最后十米 | 直接改库或上线，漏掉密钥、权限、隐私或生产构建 | 高风险操作先确认计划；发版/上线前静默巡检 5 项生产阻塞缺口 |
| 多文件夹项目与切换 AI 工具 | 找不到对应项目、技术栈串味、长会话遗忘红线 | 按目录自动绑定与隔离项目，通用习惯与单项目规则分层管理 |

![核心能力全景](docs/images/capability-mindmap-v3.webp)

---

## 实战演示

以一个线上导出接口 `/api/export` 的三轮真实协作为例，看看 IntentOS 如何把口语需求一路稳住：

### 第一轮 · 拆清任务、红线与延期项

![Intent Decomposition](docs/images/intent-decomposition-v2.webp)

```text
v1  任务交接
  U1.1  当前优先项 · 先把 /api/export 加上每分钟限流
  U1.2  限制       · 别动现有的登录鉴权逻辑
  U1.3  待讨论     · 要不要顺便把错误码统一重构一下
  U1.4  延期项     · Redis 集群支持下个版本再做
```

### 第二轮 · 自动分流，该拦就拦、该放就放

| 你的表达 | 系统动作 |
| --- | --- |
| 宽泛需求、中途想换技术栈、指代不清或高风险操作 | 拦截盲目执行，用大白话问 1 个关键问题并附默认推荐 |
| 夹带红线 / “顺便优化” / 举例说明 / 修报错 / 发版上线 | 拆清边界并自动附带对应护栏、替代方案对比或上线体检 |
| 前文已明确目标与参数，或已被个人习惯覆盖 | 直接放行，不拖慢日常小改动 |

### 第三轮 · 中途改口与干净续接

> 「单机限流先停掉，这版直接做租户级配额；不动登录鉴权照旧。」

![项目变更流程](docs/images/change-workflow-v2.webp)

- 原先的“单机限流”标为**已停止**并提醒清理遗留代码，新增“租户级配额”与新版验收，既有红线自动延续到 `v2`。
- 对话变长后直接开一个干净新会话，系统只交接当前待办、有效红线、个人偏好与最新验收，不被前面冗长试错对话拖慢；旧版迟交按原版本留档，未实测的条件保持未知，绝不拿旧结果冒充新版通过。

---

## 个人框架与多项目隔离

![渐进式技术栈蓝图与偏好进化环](docs/images/blueprint-and-loop-v3.webp)

### 按阶段解锁的可选技术栈蓝图

不知道怎么搭工程时，内置 3 套可选渐进式蓝图（独立 SaaS / 现代 Web 应用 / 本地工具服务），不强绑定、随时可替换；以独立 SaaS 蓝图为例，首版只开最小核心，用到再加组件：

| 阶段 | 推荐组合 | 启用时机 |
| --- | --- | --- |
| **Stage 0 · 最小骨架** | GitHub · Codex / Claude Code / Cursor · Vercel · Supabase | 第 1 天打通 1 条端到端真链路并可部署 |
| **Stage 1 · 商业化** | Clerk / Supabase Auth · Stripe · Resend · Upstash Redis · Namecheap + Cloudflare DNS | 需要登录、收费、防刷或自定义域名 |
| **Stage 2 · 增长运维** | Supabase `pgvector` → Pinecone · PostHog · Sentry | 有真实流量与线上反馈 |

### 多文件夹与多 Agent 协同

| 场景 | 工作方式 | 实际效果 |
| --- | --- | --- |
| **同时做多个项目** | 每个项目自动绑定到具体文件夹路径 | 打开哪个目录就续接哪个项目，不会建重或串库 |
| **技术栈各不相同** | 通用个人习惯全局共享，项目技术栈仅绑定当前项目 | Next.js 项目与 Python 项目互不串味 |
| **多工具协同同一项目** | 同一目录自动对齐同一版本基线，带并发冲突保护 | 两个 AI 工具同时改同一项目时不会互相静默覆盖进度 |
| **敏感项目物理隔离** | 支持按文件夹单独指定本地数据文件 | 物理上完全独立，互不可见 |

![系统交互架构](docs/images/interaction-sequence-v2.webp)

---

## 常见问题

<details>
<summary><strong>Q1：接入 IntentOS 会替代我原来的 Cursor / Claude Code / Codex 吗？</strong></summary>

不会。你依然在自己习惯的 AI 编程工具里照常聊天、写代码、跑命令。IntentOS 只是运行在本机后台的一层轻量“需求对齐与防失控助手”，不接管代码读写和终端权限。

</details>

<details>
<summary><strong>Q2：我平时只是改个按钮颜色或改一行文案，它会每句话都啰嗦追问吗？</strong></summary>

不会。意图清楚的日常小修改会直接零开销放行；只有在需求过于宽泛、中途想大换技术栈、存在高风险操作，或到达发版/上线等关键节点时，系统才会介入提醒。

</details>

<details>
<summary><strong>Q3：我电脑里同时有好几个不同文件夹的项目，怎么保证不混乱？</strong></summary>

每个项目在启动时会绑定到对应的文件夹路径，新会话或切换不同 AI 工具打开该目录时会自动找回对应的项目记录；同时个人通用习惯和单项目技术栈分层存放，互不串味。敏感项目还可以在配置里指定独立的数据文件路径实现物理分库。

</details>

<details>
<summary><strong>Q4：我的代码、需求和偏好记录会上传到云端吗？</strong></summary>

不会。IntentOS 完全本地运行，所有记录仅保存在你电脑本机的 SQLite 文件里，无需注册账号，也没有任何云端遥测或数据上报。

</details>

<details>
<summary><strong>Q5：我是编程小白，不懂技术架构和上线安全，用它真的能少踩坑吗？</strong></summary>

这正是 IntentOS 重点解决的场景：开工前帮你用大白话定清首版范围并对比更省坑的主流方案；做到一半手痒想换框架时拉你一把；卡在修 Bug 死循环时提醒停手换思路；准备上线前帮你排查密钥暴露、硬编码本地地址、数据库权限规则与真实构建等最容易卡住小白的坑。

</details>

---

## 进阶与开发者参考

<details>
<summary>展开查看：源码运行（CLI / HTTP）、按目录独立分库配置与底层接口分组</summary>

#### 1. 从源码本地运行（CLI / OpenAPI HTTP）

```sh
uv sync --frozen

# 查看可选技术栈蓝图或按目录列出本机项目
uv run intentos profile blueprints indie_saas
uv run intentos projects --workspace /path/to/your-repo

# 启动本地 HTTP API（文档见 http://127.0.0.1:8765/docs）
uv run intentos serve --port 8765
```

#### 2. 为单个项目配置独立本地数据库（可选）

默认本机项目存在 `~/.intentos/mcp.sqlite3` 并按文件夹路径隔离；若希望某个项目彻底物理分库，在项目配置里加上 `INTENTOS_DB`：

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

#### 3. 底层能力模块一览（接入后由 AI 工具自动按需调用，无需手动记忆）

- **单轮路由与澄清**：`dispatch`
- **偏好与渐进式蓝图**：`profile_read`、`profile_update`
- **按需工程审查**：`review_guide`（内置 14 套纯只读检查清单，涵盖方案对比、异常排查、原型规范、防失控构建与上线自检）
- **项目版本与验收**：`project_start`、`project_prepare`、`project_change`、`project_handoff`、`project_version`、`project_delivery`、`project_deliveries`

</details>

---

## 使用边界与路线图

### 使用边界

- **本地优先**：数据仅保存在本机 SQLite，跨工具复用仅限同一台电脑，不含云端同步。
- **零执行权限**：不直接读写业务代码、不替你执行命令，最终决策与操作权限始终归属你和宿主工具。
- **拒绝静默漂移**：未确认的想法不改基线，未确认的习惯不生效，未实测或模拟数据不标为通过。

### 路线图

- [x] **v1.0.0** — 开工前主流方案对比、四维意图对齐、垂直切片与防失控构建护栏、中途换栈刹车、多轮失败熔断、上线前 5 项巡检、多文件夹目录隔离与跨 Agent 偏好进化环。
- [ ] **下一阶段** — 项目级规则导入/导出模板（便于团队仓库共享约定）、更多垂直场景蓝图与更轻量的可视化状态面板。

---

## 许可协议

本项目采用 **[Apache-2.0 with Additional Conditions](LICENSE)**：个人学习、研究及组织内部研发工作流免费使用；未经书面商业授权，禁止将本项目及其衍生作品包装为付费商业产品或面向第三方提供收费托管 SaaS / MCP / API 服务，且不得移除版权与协议声明。
