# Smart Classroom Terminal Ops

智慧教室终端批量运维与软件版本审查平台。

这是一个脱敏后的真实场景项目样例，用于展示如何基于 MeshCentral、内网文件服务、轻量 Python API、Windows C# 客户端和 Web 命令生成器，实现教室终端的软件分发、版本审查、状态报表与批量更新 SOP。

> 本仓库不包含真实单位名称、内网地址、MeshAgent 安装包、商业软件安装包、真实日志或真实拓扑图。所有 IP、终端名和软件名均已替换为示例值。

## Project Value

在多媒体教室、培训机房、智慧教室等场景中，终端数量多、软件版本不一致、现场更新窗口短、操作人员技术水平参差不齐。这个项目的目标是把原本依赖人工经验的终端维护流程，整理成可复制、可审查、可交付的工具链：

- 批量下发软件与脚本，减少逐台登录操作
- 自动采集软件版本和安装日期，形成状态报表
- 根据基准版本判断缺失、落后、达标、领先
- 将复杂命令封装为 Web 表单和一键复制流程
- 将批量更新步骤沉淀为 SOP，便于交接和复盘

这个项目可以作为 IT 自动化、AI 应用实施、Dify/RAG 知识库落地的业务底座。后续可将 SOP、故障案例和软件状态报表接入知识库，形成“智慧教室 AI 运维助手”。

## Features

- 基于 MeshCentral 的终端远程管理与批量命令下发流程
- Web 命令生成器：生成下载、静默安装、清理、巡检等命令
- Windows Scout 客户端：扫描注册表中的软件版本与安装日期
- Python 数据接收服务：接收客户端上报并生成软件状态 CSV
- 软件基准版本对比：识别缺失、落后、达标、领先状态
- 示例 GUI 安装自动化脚本：处理必须以登录用户身份运行的安装器
- 批量更新 SOP：覆盖解除保护、下发、安装、清理、恢复保护流程

## Architecture

```text
Operator
  -> Web command generator
  -> MeshCentral remote command execution
  -> Windows classroom terminals
  -> Scout client scans installed software
  -> Python receiver stores status report
  -> CSV report supports update decisions
```

See [docs/architecture.md](docs/architecture.md) for the detailed architecture and data flow.

## Repository Structure

```text
src/
  server.py                              # Software report receiver, port 8081
  db_server.py                           # Simple room metadata API, port 8088
  scout.cs                               # Windows software inventory client
  gui_installer_automation_example.ps1   # Example GUI installer automation
web/
  command-generator.html                 # MeshCentral command generator
  clock.html                             # Browser clock page example
docs/
  batch-update-sop.md                    # Batch update SOP
  architecture.md                        # Architecture and workflow
  demo-flow.md                           # Demo script for interviews
  resume-summary.md                      # Resume-ready project summary
examples/
  software_baseline.example.txt          # Version baseline example
  software_status_report.example.csv     # Sanitized report example
```

## Quick Start

1. Prepare a file server and put your installers/scripts under a public internal path.
2. Copy `examples/software_baseline.example.txt` to `software_baseline.txt` and edit software names/versions.
3. Start the receiver service:

```bash
OPS_LOG_DIR=/data/04-Docs \
OPS_BASELINE_FILE=/data/03-Scripts/software_baseline.txt \
python src/server.py
```

4. Compile the Scout client on Windows:

```bat
set OPS_SERVER_IP=YOUR_SERVER_IP
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /target:winexe /out:Scout.exe src\scout.cs
```

5. Open `web/command-generator.html`, replace `YOUR_SERVER_IP`, generate commands, and execute them through MeshCentral.

## What This Project Demonstrates

This project is designed as a practical implementation case for IT automation and AI application implementation roles:

- Turning scattered classroom operation tasks into a repeatable SOP
- Building a lightweight inventory and reporting pipeline
- Designing a command generation tool for non-developer operators
- Preparing operational documents that can later be connected to a Dify/RAG knowledge base

For resume wording, see [docs/resume-summary.md](docs/resume-summary.md).

## Security Notes

- Do not publish real MeshAgent installers.
- Do not publish commercial software installers.
- Do not publish internal IP addresses, device names, topology diagrams, logs, or organization names.
- Use this repository as a sanitized implementation template, not as a production deployment package.

## MeshCentral

MeshCentral is an open-source remote monitoring and management project licensed under Apache 2.0. This repository does not include MeshCentral source code; it only demonstrates a workflow built around MeshCentral command execution.
