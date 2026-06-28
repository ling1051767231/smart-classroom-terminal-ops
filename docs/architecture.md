# Architecture

This project is a sanitized smart classroom operations platform built around three operational loops.

## 1. AI troubleshooting loop

```text
User question
  -> OPS CENTER AI entry
  -> Backend proxy / Dify public app
  -> Dify workflow
  -> Fault classification
  -> Conditional branch
  -> RAG knowledge retrieval
  -> Standardized troubleshooting answer
```

The workflow classifies questions into network, audio, display, recording, usage guide, Keda board, or fallback categories. Each category uses a dedicated prompt and knowledge base to avoid mixing unrelated troubleshooting steps.

## 2. MeshCentral command loop

```text
Operator
  -> Web command generator
  -> Copy generated PowerShell command
  -> MeshCentral terminal execution
  -> Classroom terminal performs download / install / cleanup / status check
```

This reduces repeated manual operations during software rollout and classroom terminal maintenance.

## 3. Scout software audit loop

```text
Scout.exe on Windows terminal
  -> scan installed software versions
  -> POST report to Python receiver
  -> generate CSV status table
  -> compare with software baseline
  -> expose result in OPS CENTER
```

The output can be used for version review, batch update planning, and interview demonstration.

## Demo

Release video: https://github.com/ling1051767231/smart-classroom-terminal-ops/releases/tag/demo-v1
