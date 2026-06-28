# Smart Classroom Terminal Ops

智慧教室终端运维与 AI 排障平台。
这是一个脱敏后的真实场景项目样例，用于展示如何把高校智慧教室的一线运维经验，整理成可演示、可复用、可交付的运维工具链。

项目覆盖四条主线：

- **AI 排障助手**：基于 Dify Workflow / RAG 知识库，将故障问题分类后路由到网络、音频、显示、录播、使用指导等专项知识库。
- **OPS CENTER 前端控制台**：统一展示教室地图、知识库与 SOP、故障排查指南、硬件拓扑、指令生成中心、AI 排障入口。
- **MeshCentral 批量运维**：通过 Web 命令生成器生成下载、安装、清理、状态审查等 PowerShell 命令，降低重复操作成本。
- **Scout 软件版本审查**：通过 C# 终端审查程序采集软件版本，Python 后端接收数据并生成 CSV 状态表，用于判断缺失、落后、达标、领先。

> 本仓库为公开展示版，不包含真实单位名称、内网地址、API Key、账号密码、MeshAgent 安装包、商业软件安装包、真实日志或真实服务器历史命令。所有 IP、教室号、终端名均已替换为示例值。

## Demo

- 演示视频：[demo-v1](https://github.com/ling1051767231/smart-classroom-terminal-ops/releases/tag/demo-v1)
- 推荐演示入口：`web/ops-center.html`
- AI 排障助手为嵌入式演示入口，真实调用时建议通过后端代理隐藏 Dify API Key。

## Architecture

```text
Operator / Teacher
  -> OPS CENTER Web Console
     -> AI Troubleshooting Assistant
        -> Dify Workflow / Chatflow
        -> Fault classification
        -> RAG knowledge retrieval
        -> Standardized answer

  -> Mesh Command Generator
     -> MeshCentral remote command execution
     -> Windows classroom terminals

  -> Scout Client
     -> Python receiver service
     -> CSV software status report
     -> Version baseline comparison
```

## Features

- Dify Workflow：故障分类、条件分支、知识库检索、专项回答节点、兜底追问。
- RAG 知识库：网络、音频、显示、录播、使用指导、科达互联黑板等专项知识沉淀。
- OPS CENTER：运维入口聚合、故障分类看板、知识库与 SOP、硬件拓扑、考试时钟、AI 排障助手。
- Mesh 命令生成器：生成软件下载、静默安装、运行、删除、终止故障进程、终端状态审查等命令。
- Scout 审查链路：C# 客户端采集软件版本，Python HTTP 服务接收并生成软件状态 CSV。
- Linux / Docker 部署思路：服务按端口拆分，便于放入内网 Linux 服务器统一维护。

## Repository Structure

```text
src/
  server.py                              # Scout software report receiver, port 8081
  db_server.py                           # Room metadata API example, port 8088
  scout.cs                               # Windows software inventory client
  gui_installer_automation_example.ps1   # GUI installer automation example
web/
  ops-center.html                        # Sanitized OPS CENTER demo page
  command-generator.html                 # MeshCentral command generator
  clock.html                             # Browser clock page example
docs/
  architecture.md                        # Architecture and workflow
  batch-update-sop.md                    # Batch update SOP
  demo-flow.md                           # Interview demo script
  resume-summary.md                      # Resume-ready project summary
examples/
  software_baseline.example.txt          # Version baseline example
  software_status_report.example.csv     # Sanitized report example
```

## Quick Start

1. Open `web/ops-center.html` in a browser to view the sanitized platform demo.
2. Open `web/command-generator.html` and replace `YOUR_SERVER_IP` with your internal file server address.
3. Start the report receiver when testing the Scout workflow:

```bash
OPS_LOG_DIR=/data/04-Docs \
OPS_BASELINE_FILE=/data/03-Scripts/software_baseline.txt \
python src/server.py
```

4. Compile Scout on Windows when you need a fresh client:

```bat
set OPS_SERVER_IP=YOUR_SERVER_IP
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /target:winexe /out:Scout.exe src\scout.cs
```

## What This Project Demonstrates

- 能将一线运维经验整理成 SOP、RAG 知识库和可复用工作流。
- 能使用 Dify 搭建问题分类、知识检索和标准化回答流程。
- 能用 Python 提供轻量 HTTP 服务，支撑终端上报和前端数据展示。
- 能围绕 MeshCentral 设计批量运维工具，而不是只停留在手工远程桌面。
- 能做脱敏整理、README、演示视频和面试讲解材料，具备 AI 应用实施交付意识。

## Security Notes

- Do not publish real MeshAgent installers.
- Do not publish commercial software installers.
- Do not publish internal IP addresses, device names, topology diagrams, logs, accounts, passwords, API keys, or organization names.
- Keep production `.env`, logs, backup packages, bash history and raw server configs outside the public repository.
