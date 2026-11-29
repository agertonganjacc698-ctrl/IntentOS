# 把 IntentOS 接到自己的 agent

![你的原话经 IntentOS 整理成任务，交给 agent执行。有影响结果的疑问时会回来澄清。](assets/how-intentos-works.webp)

## 安装工具

下载并解压安装包，在解压目录打开终端，运行下面的命令。首次安装需要联网。[下载安装包](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v0.1.0/IntentOS-MCP-0.1.0.zip) · [安装 uv](https://docs.astral.sh/uv/getting-started/installation/)

```sh
uv tool install --python 3.12 ./intentos_mcp-0.1.0-py3-none-any.whl
uv tool dir --bin
```

第二行会显示程序所在的目录。macOS 和 Linux 的程序名是 `intentos-mcp`，Windows 是 `intentos-mcp.exe`。

## 接入 agent

在 agent 的 MCP 设置里添加本地服务。名称填 `intentos`，启动方式选 `stdio`，命令填程序的完整路径，参数留空。使用 `mcpServers` 格式的 agent 可以复制这个配置，再换成自己的路径。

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
<summary>用 Codex 命令行接入</summary>

macOS 或 Linux 运行下面的命令。

```sh
codex mcp add intentos -- "$(uv tool dir --bin)/intentos-mcp"
```

Windows PowerShell 使用这一行。

```powershell
codex mcp add intentos -- (Join-Path (uv tool dir --bin) 'intentos-mcp.exe')
```

</details>

<details>
<summary>用 DSH 接入</summary>

在 macOS 或 Linux 的解压目录加载随包配置。

```sh
PATH="$(uv tool dir --bin):$PATH" dsh --profile headless --patch ./dsh.patch.yml '请列出 IntentOS 可用的工具'
```

</details>

## 开始对话

保存设置，打开一个新会话。可以用这句虚构的书单需求试一下。

> 请用 IntentOS 处理这条需求。先做书单搜索，分享按钮以后再做。

展开 agent 的工具调用记录，看到 IntentOS 的 `dispatch` 就说明接通了。支持 Skill 的 agent还可以加载包内的 `skills/intentos/`，让它参考这份说明判断何时调用服务。

自己开发 agent 时，先发现服务提供的工具，再把用户原话传给 `dispatch`，例如 `{"text":"给书单加个搜索框"}`。根据返回结果继续执行、补充解读或向用户提问。

项目记录默认保存在本机。需要单独存放时，可在服务配置中用环境变量 `INTENTOS_DB` 指定数据库路径。
