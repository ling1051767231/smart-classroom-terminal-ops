# AI 教室终端智能运维平台

一个基于 Dify Workflow、RAG 知识库、FastAPI、MeshCentral 和 PowerShell 的 AI 运维助手项目。

本项目面向学校教师机、智慧教室、机房终端等批量设备运维场景，用于将老师或运维人员的自然语言故障描述，转化为：

- AI 故障问诊流程
- SOP 知识库检索结果
- 标准化排查步骤
- MeshCentral 远程运维命令
- 终端软件资产采集报表

项目来源于真实学校信息化运维场景，可扩展到医院、政企办公终端、连锁门店终端、培训机构机房等批量终端管理场景。

## 项目来源说明

这个仓库不是直接公开生产环境代码，而是把一年半工作里积累的处理经验、排障思路和批量运维流程，在离职前后集中整理、复现成一个脱敏版本的演示项目。公开版重点展示问题拆解、工具链设计、SOP 沉淀和 AI 排障集成思路，不包含真实单位数据、内网环境或生产密钥。

## 项目背景

学校智慧教室和教师机数量多，终端分散在不同教学楼和教室中。传统维护方式依赖人工报修、现场排查和手动记录，常见问题包括：

- 故障描述不清晰，老师经常只反馈“电脑打不开”“没有声音”“投影不显示”。
- 新人运维人员缺少本校设备、教室类型和系统环境知识。
- 常见问题 SOP 分散在个人经验、文档或聊天记录中。
- 软件版本、系统状态、资产清单难以统一统计。
- 远程维护工具和知识库之间缺少联动。

本项目尝试把 AI 问诊、RAG 知识库、远程命令生成和终端资产采集串联起来，让学校终端运维从“人工经验驱动”转向“知识库 + 自动化 + AI 辅助”的方式。

## 核心功能

### 1. Dify Workflow 故障问诊

- 接收自然语言故障描述，例如“F211电脑没网怎么处理？”。
- 通过故障分类 Prompt 判断问题类型。
- 按网络、音频、显示、录播、使用指导、科达互联黑板等类别进入不同分支。
- 信息不足时进入兜底追问，要求补充教室号、设备类型和具体现象。

### 2. RAG 运维知识库

- 将一线运维记录整理为专项 SOP 知识库。
- 网络、音频、显示、录播、使用指导等内容拆分管理，降低检索污染。
- 回答节点基于知识库结果输出可执行步骤，避免模型自由发挥。

### 3. OPS CENTER 运维入口

- 提供一个脱敏后的 Web 演示页面。
- 聚合态势总览、IP 档案库、知识库与 SOP、故障排查指南、硬件拓扑图纸、指令生成中心、Mesh 控制台等入口。
- 页面右下角嵌入 AI 排障助手，便于以真实业务系统形态演示。

### 4. 后端 API 代理

- 前端不直接请求 Dify，避免在浏览器源码里暴露 `DIFY_API_KEY`。
- FastAPI 后端读取服务器环境变量中的 API Key，再转发请求到 Dify。
- 对外只暴露本地代理接口，例如：

```text
POST /ai/chat
```

示例地址统一使用脱敏写法：

```text
http://demo-gateway.local:8089/ai/chat
```

### 5. MeshCentral 与 PowerShell 自动化

- 将常见运维动作整理为可远程执行的 PowerShell 命令。
- 支持软件分发、静默安装、缓存清理、服务检查、进程检测、故障中止等场景。
- 与 MeshCentral 远程控制和命令执行能力结合，减少重复现场操作。

### 6. 终端资产采集与报表

- 通过 Scout 客户端示例采集终端软件版本、系统版本、主机名、IP、磁盘信息等数据。
- Python/FastAPI 接收上报数据。
- 输出 CSV / Excel 报表，用于软件版本审计和巡检结果整理。

## Architecture

```mermaid
flowchart TD
    U["用户 / 运维人员"] --> W["OPS CENTER Web 页面"]
    W --> P["FastAPI 后端代理 /ai/chat"]
    P --> D["Dify Workflow"]
    D --> C["故障分类 Prompt"]
    C --> B["条件分支路由"]
    B --> K1["网络 SOP 知识库"]
    B --> K2["音频 SOP 知识库"]
    B --> K3["显示 SOP 知识库"]
    B --> K4["录播 SOP 知识库"]
    B --> K5["使用指导知识库"]
    K1 --> A["标准化排查建议"]
    K2 --> A
    K3 --> A
    K4 --> A
    K5 --> A
    A --> M["MeshCentral 命令生成"]
    M --> PS["PowerShell 远程执行 / 软件安装 / 巡检"]
    PS --> S["Scout 客户端采集终端信息"]
    S --> API["FastAPI 数据接收"]
    API --> R["CSV / Excel 报表"]
```

## Demo 演示

2 分钟演示视频展示以下流程：

1. 打开 OPS CENTER 页面。
2. 输入教室终端故障描述，例如“电脑没有声音”。
3. Dify Workflow 进行故障分诊。
4. RAG 知识库检索对应 SOP。
5. 输出标准化排查步骤。
6. 展示指令生成中心和运维资料入口。

演示视频已上传到 GitHub Release：

- Release 页面：[demo-v1](https://github.com/ling1051767231/smart-classroom-terminal-ops/releases/tag/demo-v1)
- 视频文件：[default.mp4](https://github.com/ling1051767231/smart-classroom-terminal-ops/releases/download/demo-v1/default.mp4)

## 项目结构

```text
src/
├─ server.py                              # Scout 软件版本上报接收服务
├─ db_server.py                           # 教室信息接口示例
├─ scout.cs                               # Windows 终端软件资产采集客户端示例
└─ gui_installer_automation_example.ps1   # GUI 安装器自动化示例

web/
├─ ops-center.html                        # OPS CENTER 脱敏演示页面
├─ command-generator.html                 # MeshCentral 命令生成器
└─ clock.html                             # 考试时钟页面示例

docs/
├─ architecture.md                        # 架构与流程说明
├─ batch-update-sop.md                    # 批量更新 SOP
├─ demo-flow.md                           # 面试演示脚本
├─ github-release-checklist.md            # GitHub 发布检查清单
examples/
├─ software_baseline.example.txt          # 软件版本基线示例
└─ software_status_report.example.csv     # 脱敏软件状态报表示例
```

## Quick Start

1. Start the local receiver API when testing the OPS CENTER acceptance dashboard:

```bash
python src/server.py
```

Then open `web/ops-center.html` in a browser and switch to `终端更新验收台`. The page first reads `http://127.0.0.1:8081/api/software-status`; if no production CSV exists, the API falls back to the sanitized example report in `examples/`.

2. Open `web/command-generator.html` and replace `YOUR_SERVER_IP` with your internal file server address.

## 技术关键词

- Dify Workflow
- RAG 知识库
- Prompt Engineering
- AI Agent / 工具调用
- FastAPI
- Python 自动化
- PowerShell
- MeshCentral
- Docker
- Linux
- 终端资产采集
- 运维自动化
- 智慧教室 / 教育信息化

## 当前状态

本项目为个人实践项目 / 原型系统，重点展示 AI 工作流、RAG 知识库、MeshCentral 命令生成、终端资产采集等核心流程。

当前已完成：

- Dify Workflow 故障问诊设计。
- RAG 运维知识库结构设计。
- OPS CENTER 演示页面。
- FastAPI 后端 API 代理示例。
- MeshCentral 命令生成示例。
- Scout 终端软件资产采集示例。
- CSV / Excel 测试结果与报表材料。
- 项目 README、截图和 2 分钟 Demo 视频。

后续可扩展：

- 登录鉴权。
- 多校区 / 多楼栋 / 多教室资产模型。
- 更完整的巡检任务调度。
- MeshCentral API 深度集成。
- 数据库持久化。
- Docker Compose 一键部署。

## 脱敏说明

公开展示版不包含真实 API Key、`.env`、真实服务器备份、真实日志、原始历史命令和敏感账号信息。README 中出现的接口地址均为示例地址，不代表真实内网服务。
