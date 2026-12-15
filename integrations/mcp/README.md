# IntentOS MCP Setup

![IntentOS Workflow](assets/workflow-v2.webp)

通过标准本地 `stdio` MCP 将 IntentOS 接入 Codex、Cursor、Claude Code、DSH 或任何自研 Agent。接入后所有文件读写与代码修改仍由你的 Agent 在授权范围内完成。

## 1. 安装 `intentos-mcp`

需要提前安装 [uv](https://docs.astral.sh/uv/getting-started/installation/)。解压本次构建的 `IntentOS-MCP-1.2.0.zip`，在解压目录运行以下命令。源码用户可在仓库根目录执行 `uv run python integrations/mcp/build_release.py` 生成同一格式的安装包。

```sh
uv tool install --python 3.12 ./intentos_mcp-1.2.0-py3-none-any.whl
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

默认存储在 `~/.intentos/mcp.sqlite3`。以下配置为当前服务指定独立数据库。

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

支持 Agent Skills 的工具可以加载包内的 `skills/intentos/SKILL.md`，让 AI 按接入说明整理需求和续接任务。

## 3. 验证接通

保存配置并新开会话，发送下面这句。

> 请调用 IntentOS 的 `profile_read`，设置 `include_blueprints=true`，列出技术栈蓝图。

工具记录中应能看到 `profile_read`。日常使用时，直接说你想解决的问题。比如“把补货页的按钮改成绿色”可以直接交给 AI。

## 4. 从一句话到首版任务

> 帮我做个给花店用的补货工具，输入现存和目标数量就能看到每种花还缺多少。首版不要登录，发邮件以后再做。先调研和评估，再动手。

下面的调用由接入的 AI 完成。用户只需提供需求和相关材料。

1. 把本轮原话交给 `dispatch` 的 `text`。如有需要，用 `history` 传此前的用户原话，用 `context` 传项目材料。
2. 收到 `needs_reading` 时，按返回的片段和工具定义补齐 `analysis`，带原请求再次调用。收到 `awaiting_user` 时，问返回的问题。续答用 `text` 和 `reply_to`，沿用原材料。
3. 收到 `ready` 后查看 `handoff`。新项目读取 `project_brief` 中的目标、首版限制和延期项。若 `implementation_requested` 为 `false`，先交付调研结论，等待用户决定。
4. 用户要求实施时，查阅实际材料、比较方案，提出可检验的首版。调用 `project_start` 时，从同一份交接读取 `intent_id` 和 `revision`。

下例演示 `project_start` 的参数。请替换意图编号、版本、项目绝对路径和样例调研数据。AI 核实来源与结论，IntentOS 校验字段、可行性、版本和行动范围。

```json
{
  "intent_id": "替换为本轮交接中的意图编号",
  "revision": 1,
  "name": "花店补货",
  "workspace_root": "/path/to/flower-shop",
  "assessment": {
    "research": [
      {
        "source": "花店样例盘点单",
        "finding": "玫瑰现有 3 枝、目标 8 枝。向日葵现有 12 枝、目标 9 枝。"
      }
    ],
    "feasible": true,
    "rationale": "表格可直接计算差额。本地页面能在录入时检查数量，适合店员逐项核对，首版选用本地页面。",
    "first_release": "逐项录入现存和目标数量，显示每种花的补货量。",
    "acceptance": [
      "玫瑰现有 3 枝、目标 8 枝时，显示应补 5 枝。",
      "向日葵现有 12 枝、目标 9 枝时，显示应补 0 枝。"
    ]
  }
}
```

省略 `tasks` 时，IntentOS 从首版范围和验收条件生成一个任务。如果缺少调研，或可行性为 `false` 或 `null`，流程停在评估阶段。说“等我确认方案后再开发”时，等用户明确答复后，再把原请求放进 `history`，以当次答复作为 `text` 重新调用 `dispatch`。

## 5. 接手与交付

- 新会话先按同一目录调用 `project_version(workspace_root="/path/to/flower-shop")`，找到 `project_id` 后调用 `project_handoff`。读取当前待办、验收条件和限制，发邮件仍在延期清单里。
- AI 按已有权限实施并实测。用 `project_delivery` 提交对应版本、任务和每项验收证据。尚未验证时将 `passed` 设为 `null`。变更需求先用 `project_prepare` 核对影响，确认后用 `project_change` 保存新版。
- 单独复核文案或代码时，可以将下面的参数交给 `review_guide`。示例中第 2 行重复了相邻按钮的操作，返回结果包含行号和建议。也可以把 `request` 换成实际写作要求，例如“写一份新手教程”。

```json
{
  "artifact": "花店补货\n点击下方按钮即可计算补货。\n[计算补货]",
  "request": "检查补货页面文案"
}
```

[IntentOS 项目首页](https://github.com/agertonganjacc698-ctrl/IntentOS)
