# Architecture

This project is a sanitized smart classroom operations platform built around three operational loops and four containerized services.

## Services Overview

| Service | File | Default Port | Tech Stack | Responsibility |
| :--- | :--- | :---: | :--- | :--- |
| `ops-web` | `web/` + `deploy/nginx.conf` | `8080` | Nginx + Static HTML/JS | Serves OPS CENTER dashboard, command generator, exam clock, and reverse-proxies `/api/`, `/db/`, `/ai/` over a single port |
| `ops-data-receiver` | `src/server.py` | `8081` | Python stdlib (`ThreadingHTTPServer`) | Receives Scout reports (`POST /`), deploy receipts (`POST /receipt`), serves acceptance API (`GET /api/software-status`) |
| `ops-ip-database` | `src/db_server.py` | `8088` | Python stdlib (`ThreadingHTTPServer`) | Manages custom classroom IP records (`GET /custom_rooms.json`, `POST /add_room`, `POST /delete_room`) |
| `ops-ai-proxy` | `src/ai_proxy.py` | `8089` | FastAPI + Uvicorn + httpx | Proxies `POST /ai/chat` to Dify without exposing `DIFY_API_KEY`; supports built-in `DEMO_MODE` when no key is set |

## 1. AI Troubleshooting Loop

```text
User question
  -> OPS CENTER floating AI assistant (web/ops-center.html)
  -> Nginx single-port reverse proxy (POST :8080/ai/chat)
  -> FastAPI backend proxy (ops-ai-proxy :8089)
  -> Dify Chatflow (or offline DEMO_MODE fallback)
  -> Fault classifier prompt (dify/prompts/01-fault-classifier.txt)
  -> Conditional branch routing (6 domains + fallback)
  -> Domain RAG knowledge retrieval
  -> Standardized troubleshooting answer
```

Each category uses a dedicated prompt and knowledge base (network, audio, display, recording, usage guide, Keda board) to avoid cross-domain retrieval pollution.

## 2. MeshCentral Batch Command Loop

```text
Operator
  -> Web command generator (web/command-generator.html)
  -> Generate PowerShell commands (download / install / cleanup / abort)
  -> Execute via MeshCentral remote terminal
  -> Classroom terminal posts execution receipt to POST :8081/receipt
```

## 3. Scout Software & Shadow Defender Audit Loop

```text
Scout.exe (src/scout.cs) on Windows terminal
  -> Fetch baseline list from internal file server
  -> Scan HKLM / Wow6432Node / HKCU / HKEY_USERS\<SID> uninstall keys
  -> Fallback to Win32 RegQueryInfoKey last-write time when InstallDate is missing
  -> Query Shadow Defender CmdTool.exe protection status for C:
  -> POST JSON report to Python receiver (:8081)
  -> Compare versions against baseline and write CSV status report
  -> Render acceptance dashboard in OPS CENTER via GET :8081/api/software-status
```

## Demo

Release video: https://github.com/ling1051767231/smart-classroom-terminal-ops/releases/tag/demo-v1
