# IntentOS MCP Setup

![IntentOS Workflow](assets/workflow-v2.webp)

通过标准本地 `stdio` MCP 将 IntentOS 接入 Codex、Cursor、Claude Code、DSH 或任何自研 Agent。接入后所有文件读写与代码修改仍由你的 Agent 在授权范围内完成。

## 1. 安装 `intentos-mcp`

需要提前安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)。下载并解压 [IntentOS-MCP-1.0.0.zip](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v1.0.0/IntentOS-MCP-1.0.0.zip)，在解压目录运行：

```sh
uv tool install --python 3.12 ./intentos_mcp-1.0.0-py3-none-any.whl
uv tool dir --bin
```

输出目录下的可执行文件为 `intentos-mcp`（Windows 为 `intentos-mcp.exe`）。

## 2. 配置本地 MCP 服务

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
<summary>Codex CLI 一行接入</summary>

```sh
# macOS / Linux
codex mcp add intentos -- "$(uv tool dir --bin)/intentos-mcp"
```

```powershell
# Windows PowerShell
codex mcp add intentos -- (Join-Path (uv tool dir --bin) 'intentos-mcp.exe')
```

</details>

<details>
<summary>DSH 接入（不改日常 profile）</summary>

```sh
PATH="$(uv tool dir --bin):$PATH" dsh --profile headless --patch ./dsh.patch.yml '请列出 IntentOS 可用的工具'
```

</details>

<details>
<summary>自定义数据库路径（INTENTOS_DB）</summary>

默认存储在 `~/.intentos/mcp.sqlite3`，可通过环境变量按项目隔离：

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

</details>

> **强烈建议加载随包 Skill**：支持 Agent Skills 的宿主可一并加载包内的 `skills/intentos/SKILL.md`，让 AI 在平时用大白话聊天时自动对齐颗粒度、沿用你的个人框架并维护项目基线。不加载 Skill 时，MCP 服务自身也可独立工作。

## 3. 验证接通

保存设置并新开一个会话，发送下面任意一句试跑：

> 请用 IntentOS 整理这条需求，先给我任务清单，别动代码。先把 /api/export 加上每分钟限流，别动现有的登录鉴权逻辑。要不要顺便把错误码统一重构一下？Redis 集群支持下个版本再做。

或者查看内置渐进式技术栈蓝图：

> 请调用 IntentOS 的 `profile_read` 看看有哪些渐进式技术栈蓝图。

在工具调用记录中看到 `dispatch` 或 `profile_read` 即已接通。遇到方案取舍、报错排查或工程卫生检查时，Agent 还可按需调用 `review_guide`。完整说明见 [IntentOS 首页](../../README.md)。
