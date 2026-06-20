# Demo Flow

This demo script is designed for interviews or project portfolio walkthroughs.

## 30-Second Version

```text
This project is a smart classroom terminal operations toolkit.
It uses MeshCentral for remote command execution, a web command generator to standardize batch operations, a C# Scout client to collect Windows software versions, and a Python receiver to generate version compliance reports.
The goal is to reduce manual terminal maintenance work and make software updates auditable and repeatable.
```

## 2-Minute Walkthrough

1. Open `web/command-generator.html`.
2. Show how the operator selects files and generates download/install/cleanup commands.
3. Explain that the generated commands are executed through MeshCentral.
4. Open `src/scout.cs`.
5. Explain that Scout scans Windows registry uninstall keys and collects software version plus install date.
6. Open `src/server.py`.
7. Explain that the Python receiver accepts JSON reports and compares versions with the baseline file.
8. Open `examples/software_status_report.example.csv`.
9. Show the report statuses: missing, outdated, compliant, ahead.
10. Open `docs/batch-update-sop.md`.
11. Explain how the SOP standardizes the batch update process.

## Interview Talking Points

- This is a real operations scenario transformed into a reusable toolkit.
- The project focuses on implementation and reliability, not just writing scripts.
- The web command generator reduces command-line mistakes for operators.
- The inventory report helps decide which terminals need updates.
- The SOP makes the process repeatable and easier to hand over.
- The same documents and reports can later be connected to Dify/RAG as an AI operations assistant.

## Questions You Can Answer With This Project

**Q: Why did you use MeshCentral?**

MeshCentral already provides remote desktop, terminal, command execution, and device grouping. The project focuses on building the automation workflow around it rather than rebuilding remote management.

**Q: Why did you write the client in C#?**

The terminals are Windows machines. C# can access Windows registry information directly and can be compiled into a lightweight executable without requiring a Python runtime on every terminal.

**Q: Why use Python on the server side?**

The server only needs to receive JSON, compare versions, write CSV reports, and log events. Python is fast to implement and easy to maintain for this type of internal operations service.

**Q: How can this connect to AI application implementation?**

The SOP, troubleshooting cases, and version reports can be used as knowledge base material. A Dify/RAG assistant can answer operator questions, recommend update steps, and explain why a terminal is marked outdated or missing software.

