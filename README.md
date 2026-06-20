# Smart Classroom Terminal Ops

智慧教室终端批量运维与软件版本审查平台。

这是一个脱敏后的项目样例，用于展示如何基于 MeshCentral、内网文件服务、轻量 Python API 和 Windows 客户端脚本，实现教室终端的软件分发、版本审查、状态报表与批量更新 SOP。

> 本仓库不包含真实单位名称、内网地址、MeshAgent 安装包、商业软件安装包、真实日志或真实拓扑图。所有 IP、终端名和软件名均已替换为示例值。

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
Admin Browser
  -> web/command-generator.html
  -> MeshCentral remote command
  -> Classroom Windows terminals
  -> src/scout.cs collects installed software versions
  -> src/server.py receives JSON reports
  -> examples/software_status_report.example.csv
```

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

## Security Notes

- Do not publish real MeshAgent installers.
- Do not publish commercial software installers.
- Do not publish internal IP addresses, device names, topology diagrams, logs, or organization names.
- Use this repository as a sanitized implementation template, not as a production deployment package.

## MeshCentral

MeshCentral is an open-source remote monitoring and management project licensed under Apache 2.0. This repository does not include MeshCentral source code; it only demonstrates a workflow built around MeshCentral command execution.

