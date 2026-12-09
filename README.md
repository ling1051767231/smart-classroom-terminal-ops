# 智慧教室终端运维与 AI 排障平台 (Smart Classroom Terminal Ops)

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-AI%20Proxy-009688?logo=fastapi&logoColor=white)
![CSharp](https://img.shields.io/badge/C%23-Windows%20Scout-512BD4?logo=csharp&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Dify](https://img.shields.io/badge/Dify-Workflow%20%2B%20RAG-155EEF)
![MeshCentral](https://img.shields.io/badge/MeshCentral-Remote%20Ops-0F172A)
![License](https://img.shields.io/badge/License-MIT-green)

一套面向**高校智慧教室、中小学机房、培训机构与政企批量 Windows 终端**的轻量级开源运维与 AI 排障工具链。

它将一线运维最痛的 3 件事串成一个闭环：
1. **AI 故障分诊（Dify + RAG + FastAPI 代理）**：把老师模糊的报修（“没声音”“黑屏”“怎么同屏”）自动分流到专项知识库，输出可执行排障步骤，信息不足时自动兜底追问。
2. **远程批量下发（MeshCentral + Web 命令生成器 + PowerShell）**：可视化工件选择、一键生成安全可复用的 PowerShell 下发/安装/清理/中止命令，减少反复跑教室。
3. **终端软件资产与影子卫士巡检（C# Scout + Python 验收台）**：自动扫描终端软件版本与 **Shadow Defender（影子卫士）保护状态**，与基线比对并生成可视化验收看板与 CSV 报表。

> **演示视频**：[点击观看 2 分钟完整流程演示（GitHub Release demo-v1）](https://github.com/ling1051767231/smart-classroom-terminal-ops/releases/tag/demo-v1)

---

## 界面预览

| OPS CENTER 态势总览 | AI 排障助手（Dify / 离线演示模式） |
| :---: | :---: |
| ![OPS CENTER 态势总览](docs/images/01-ops-center-dashboard.png) | ![AI 排障助手回答](docs/images/02-ai-assistant-chat.png) |

| MeshCentral 批量命令生成器 | 智慧教室硬件拓扑与弱电连线 |
| :---: | :---: |
| ![Mesh 下发命令生成器](docs/images/03-command-generator.png) | ![硬件拓扑图纸](docs/images/04-hardware-topology.png) |

---

## 核心工程亮点（来自真实一线踩坑沉淀）

与常见“纯套壳问答 Demo”不同，本项目保留了真实机房批量运维中几个最关键的工程细节：

1. **解决 `SYSTEM` 权限扫不到用户级软件的经典痛点（[src/scout.cs](src/scout.cs)）**
   通过 MeshCentral 远程执行采集脚本时，进程默认以 `SYSTEM` 权限运行，直接查 `HKCU` 会漏掉装在用户目录下的微信、雨课堂等软件。`Scout` 客户端同时遍历 `HKLM`、`Wow6432Node`、`HKCU` 以及 `HKEY_USERS\<SID>`，确保不漏报。
2. **Win32 API 补齐缺失的安装日期（[src/scout.cs](src/scout.cs)）**
   部分国内软件不在注册表写入 `InstallDate`。`Scout` 通过 P/Invoke 调用 `advapi32.dll` 的 `RegQueryInfoKey` 读取注册表项最后写入时间作为兜底安装日期。
3. **影子卫士（Shadow Defender）保护状态自动审计（[src/scout.cs](src/scout.cs) + [src/server.py](src/server.py)）**
   机房批量更新软件前最怕“忘了退出影子模式，重启后白忙活”。`Scout` 自动调用 `CmdTool.exe /list` 检测 `C:` 盘处于 `保护中` 还是 `未保护`，并在 OPS CENTER「终端更新验收台」集中高亮告警。
4. **前后端密钥隔离 + 零 Key 开箱体验（[src/ai_proxy.py](src/ai_proxy.py)）**
   前端页面不直接请求 Dify，统一走 FastAPI `/ai/chat` 代理，避免浏览器源码泄露 `DIFY_API_KEY`；同时内置 `DEMO_MODE`，即使暂未配置 Dify Key 也能直接体验完整的 6 类故障分诊交互。

---

## 系统架构

```mermaid
flowchart TD
    U["运维人员 / 教师"] --> WEB["ops-web (Nginx :8080 统一入口与反向代理)<br/>OPS CENTER / 命令生成器"]

    WEB -->|/ai/* → POST /ai/chat| PROXY["ops-ai-proxy (FastAPI :8089)"]
    PROXY -->|配置 DIFY_API_KEY| DIFY["Dify Chatflow (6 类路由 + 兜底)"]
    PROXY -.->|未配置 Key 时| DEMO["内置离线演示分诊模式"]
    DIFY --> RAG["专项 RAG 知识库<br/>网络 / 音频 / 显示 / 录播 / 使用指导 / 科达"]

    WEB -->|/db/* → 教室档案增删查| DB["ops-ip-database (Python :8088)<br/>custom_rooms.json"]
    WEB -->|/api/* → 软件验收状态| RECV["ops-data-receiver (Python :8081)<br/>版本对比引擎 + CSV 报表"]

    WEB -->|生成 PowerShell 命令| MESH["MeshCentral 远程终端"]
    MESH -->|下发软件 / 执行巡检| PC["Windows 教室终端<br/>Scout.exe (C#) + Shadow Defender 检测"]
    PC -->|POST / 软件版本 & 影子状态<br/>POST /receipt 下发回执| RECV
```

Dify 条件分支路由配置示意：

![Dify 条件分支配置](docs/images/05-dify-branch-routing.png)

> 完整脱敏后的 Dify 分类与回答 Prompt 模板已收录至 [`dify/prompts/`](dify/prompts/)。

---

## 快速开始（10 秒跑通全套演示）

### 方式一：Docker Compose 一键启动（推荐）

```bash
git clone https://github.com/ling1051767231/smart-classroom-terminal-ops.git
cd smart-classroom-terminal-ops

# 可选：如需对接你自己的 Dify，复制 .env.example 为 .env 并填入 DIFY_API_KEY
# 不配置则默认启用 DEMO_MODE 离线演示模式
cp .env.example .env

docker compose up -d --build
```

启动完成后**仅需开放 `8080` 单端口**（Nginx 已自动反向代理 `/api/`、`/db/`、`/ai/` 到后端容器，无需在云安全组放行 8088/8089），直接访问：
* **OPS CENTER 控制台**：`http://127.0.0.1:8080`
* **Mesh 命令生成器**：`http://127.0.0.1:8080/command-generator.html`
* **考试时钟页面**：`http://127.0.0.1:8080/clock.html`
* **本机服务健康检查**：
  * 软件验收接收服务：`http://127.0.0.1:8081/health`
  * 教室 IP 档案服务：`http://127.0.0.1:8088/health`
  * AI 排障代理服务：`http://127.0.0.1:8089/health`

*(提示：如果你修改了 `deploy/nginx.conf`，记得执行 `docker compose restart ops-web` 使新配置生效。)*

### 方式二：本地 Python 直接启动（兼容 Windows / Linux）

`src/server.py` 与 `src/db_server.py` 仅依赖 Python 标准库，零外部依赖即可运行：

```bash
# 1. 启动软件版本上报与验收接口 (:8081)
python src/server.py

# 2. 启动自定义教室 IP 档案接口 (:8088)
python src/db_server.py

# 3. 安装依赖并启动 FastAPI AI 排障代理 (:8089)
pip install -r requirements.txt
uvicorn src.ai_proxy:app --host 0.0.0.0 --port 8089
```

启动后直接用浏览器双击打开 `web/ops-center.html`（`file://` 模式下前端会自动请求 `127.0.0.1:8081 / 8088 / 8089`，无需手工修改代码中的 IP）。

---

## 项目目录结构

```text
smart-classroom-terminal-ops/
├─ src/
│  ├─ ai_proxy.py                         # FastAPI AI 排障代理 (:8089，支持 Dify 与离线演示模式)
│  ├─ server.py                           # Scout 软件上报、版本对比引擎与验收 API (:8081，Python 标准库)
│  ├─ db_server.py                        # 教室 IP 档案增删查接口 (:8088，Python 标准库)
│  ├─ scout.cs                            # Windows C# 采集客户端（跨 SID 注册表 + 影子卫士检测）
│  └─ gui_installer_automation_example.ps1# GUI 安装器自动化示例脚本
├─ web/
│  ├─ ops-center.html                     # OPS CENTER 运维控制台（态势总览 / IP 库 / 验收台 / AI 助手）
│  ├─ command-generator.html              # MeshCentral PowerShell 批量命令生成器
│  └─ clock.html                          # 教室考试时钟静态页
├─ dify/
│  └─ prompts/                            # 脱敏后的 Dify 故障分类与专项回答 Prompt 模板
├─ deploy/
│  └─ nginx.conf                          # ops-web 容器 Nginx 配置
├─ docs/
│  ├─ images/                             # 脱敏界面与工作流截图
│  ├─ architecture.md                     # 三大业务闭环与架构说明
│  ├─ batch-update-sop.md                 # 批量软件更新标准 SOP
│  └─ demo-flow.md                        # 2 分钟演示讲解脚本
├─ examples/
│  ├─ software_baseline.example.txt       # 软件版本基准配置示例
│  └─ software_status_report.example.csv  # 脱敏软件验收报表示例（含影子卫士状态）
├─ Dockerfile
├─ docker-compose.yml
├─ requirements.txt
└─ .env.example
```

---

## 编译 Windows Scout 客户端（可选）

使用 Windows 自带 .NET Framework 编译器即可生成单文件 `Scout.exe`（先将 `src/scout.cs` 中的 `YOUR_SERVER_IP` 改为你的内网服务器地址）：

```powershell
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /out:Scout.exe src\scout.cs
# 运行示例（若影子卫士设置了密码可传入 /sdpwd:参数）
.\Scout.exe
```

---

## 项目来源与脱敏说明

本项目源自作者在高校智慧教室一线运维实践中的工具链沉淀，公开仓库为完全脱敏后的可复现版本：
* **不包含**真实单位名称、校区/楼栋敏感信息、内网/公网 IP、真实账号密码、API Key、MeshAgent 安装包或生产日志。
* **保留了**完整的工程闭环逻辑、软件版本比对算法、Windows 跨 SID 注册表与影子卫士检测源码、Dify 分诊 Prompt 设计以及一键 Docker Compose 联调能力。

如果你也在做学校机房、智慧教室或企业桌面批量运维，欢迎提 Issue 交流，或点个 **Star** 收藏备用！
