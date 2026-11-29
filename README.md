# IntentOS

IntentOS 把口语需求整理成任务，交给 **agent执行**。agent 是能调用工具完成工作的程序，可以是 Codex，也可以是你自己开发的程序。IntentOS 会区分明确要求和随口一提的想法，需要你决定时先问你。

[下载安装包](https://github.com/agertonganjacc698-ctrl/IntentOS/releases/download/v0.1.0/IntentOS-MCP-0.1.0.zip) · [接入自己的 agent](integrations/mcp/README.md)

## 从一句话开始

假设你正在做一个书单应用，可以这样跟它说。

> 用 IntentOS 帮我理一下。先给书单加个搜索框。封面要不要换？分享按钮以后再做。

![书单搜索现在做，要不要换封面由你决定，分享按钮以后再做。](docs/images/intent-explained.webp)

如果你后来改口说“搜索先放一放，这版先按作者分组”，当前任务和验收条件就会一起更新。另一个 agent 接手同一项目时，也知道要检查同一作者的书是否排在一起。

## 接到自己的 agent

IntentOS 通过 MCP 接入。MCP 是让 agent 调用本机工具的接口。在解压目录安装 `intentos-mcp`，将它添加为 agent 的本地服务，就可以在原来的聊天窗口使用。支持 Skill 的 agent也可以加载包内的使用说明。[Codex、DSH 和其他 agent 的配置方法](integrations/mcp/README.md)
