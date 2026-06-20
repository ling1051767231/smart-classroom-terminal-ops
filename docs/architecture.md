# Architecture

## Background

In a smart classroom or training-room environment, operators often need to update common teaching software, verify versions, handle protected system images, and keep many Windows terminals in a consistent state. Doing this manually is slow and error-prone.

This project turns the workflow into a lightweight operations toolkit.

## Components

```text
Internal File Server
  - Hosts installers, scripts, Scout client, and baseline config

MeshCentral
  - Provides remote desktop, terminal, command execution, and file operations

Web Command Generator
  - Generates download, install, cleanup, inspection, and protection-switch commands
  - Reduces manual command writing errors

Windows Scout Client
  - Written in C#
  - Reads installed software information from Windows registry
  - Reports software version and install date by HTTP POST

Python Receiver
  - Receives software inventory reports
  - Compares versions against a baseline file
  - Generates CSV status reports

SOP Documents
  - Standardize the batch update process
  - Make the workflow easier to hand over and audit
```

## Data Flow

```text
1. Operator updates the software baseline file.
2. Operator opens the web command generator.
3. Operator copies generated commands into MeshCentral.
4. Classroom terminals download installers or run Scout.
5. Scout scans installed software from Windows registry.
6. Scout posts JSON reports to the Python receiver.
7. Python receiver compares current versions with baseline versions.
8. Receiver writes a CSV status report.
9. Operator uses the report to decide which terminals need updates.
```

## Deployment Model

```text
          +--------------------+
          | Operator Browser   |
          +---------+----------+
                    |
                    v
          +--------------------+
          | Command Generator  |
          +---------+----------+
                    |
                    v
          +--------------------+
          | MeshCentral        |
          +---------+----------+
                    |
                    v
          +--------------------+
          | Windows Terminals  |
          +---------+----------+
                    |
                    v
          +--------------------+
          | Scout Client       |
          +---------+----------+
                    |
                    v
          +--------------------+
          | Python Receiver    |
          +---------+----------+
                    |
                    v
          +--------------------+
          | CSV Status Report  |
          +--------------------+
```

## Why This Design

- MeshCentral handles remote access and command execution, avoiding the need to build a remote-control system from scratch.
- C# is used for the Windows inventory client because the target terminals are Windows machines and registry access is straightforward.
- Python is used on the server side for simple HTTP receiving, CSV generation, and quick operational iteration.
- The web command generator turns risky command-line operations into a repeatable UI workflow.
- SOP documents make the project usable by more than one operator.

## Possible Improvements

- Replace CSV output with SQLite or PostgreSQL.
- Replace `http.server` with FastAPI.
- Add authentication and role-based access control.
- Add a dashboard for version compliance rate.
- Add task execution receipts and failure retry logic.
- Connect SOP and report data to a Dify/RAG knowledge base for AI-assisted troubleshooting.

