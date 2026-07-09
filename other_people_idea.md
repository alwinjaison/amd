# rtq-smart-router: Hybrid Zero-Token Semantic LLM Query Router

## Executive Summary
The **rtq-smart-router** is a high-performance, resource-efficient hybrid AI agent built for the AMD Developer Hackathon: ACT II (Track 1). It is designed to solve a critical enterprise challenge: managing AI API expenditures without compromising system accuracy or user experience. Under the hackathon's rules, submissions are ranked by total Fireworks API tokens consumed, meaning that standard high-end LLM deployments suffer a significant leaderboard penalty. To overcome this, the **rtq-smart-router** implements a local, zero-token classification stack using a 2-bit quantized Gemma 4 E2B model running inside a constrained Docker environment (4 GB RAM, 2 vCPUs). It routes user queries dynamically to specialized downstream models on the Fireworks API, maximizing response accuracy while keeping token usage to the absolute minimum.

---

## Core Architecture & Local Router
The agent uses a two-tiered semantic classification strategy:

1. **Local SLM Router (Gemma 4 E2B)**: Upon container boot, the agent spawns a background `llama-server` instance compiled from source via CMake. It loads a highly optimized 2-bit quantized version of Google's Gemma 4 E2B model (`gemma-4-E2B-it-Q2_K.gguf`, ~3 GB). Using local inference, which costs zero Fireworks tokens, the router zero-shot classifies incoming prompts into 8 distinct capability domains: *Factual Knowledge, Mathematical Reasoning, Sentiment Analysis, Summarization, Named Entity Recognition (NER), Code Debugging, Logic Puzzles, and Code Generation*. To fit within the strict 4 GB RAM limit, the server context is capped at 512 tokens and restricted to 2 CPU threads, keeping memory consumption safely under 3.25 GB.
2. **Regex Fallback Layer**: If the local server encounters a cold-start delay exceeding 90 seconds or fails during a query, the agent seamlessly transitions to a robust regex classifier. This classifier uses expanded semantic keyword matching to accurately detect code structures, entity queries, and logical constraints, ensuring 100% uptime and reliability under high load.

---

## Quality-Maximized Cloud Model Routing
A key optimization of our router is **Quality-Maximized Routing**. Because the hackathon leaderboard ranks submissions by the total count of input and output tokens (rather than monetary cost), a token from a premium model has the same footprint as a token from a cheap model. Premium models (e.g. MiniMax M3 or Kimi K2.7 Code) possess far superior instruction-following capabilities compared to small 8B models. They adhere strictly to formatting limits (e.g., "Output only the code block"), avoiding verbose introductory filler and actually reducing total output token count.

The `rtq-smart-router` parses the `ALLOWED_MODELS` list at runtime and dynamically maps the Moonshot Kimi and MiniMax model families into three capability tiers:
*   **Coding Tier** (`kimi-k2.7-code`, `qwen2.5-coder`): Assigned to code generation and debugging tasks.
*   **Reasoning/SOTA Tier** (`minimax-m3`, `kimi-k2.6`, `llama-3.1-70b`): Assigned to math, logic, factual, summarization, and NER. This ensures the agent clears the accuracy gates with near-perfect scores while maintaining strict, concise outputs.
*   **Cheap Tier** (`minimax-m2`, `kimi-k2.5`, `llama-3.1-8b`): Reserved solely for simple sentiment classification, where smaller models easily satisfy accuracy gates.

---

## Robust Build & Deployment Pipeline
The workspace includes a complete Docker build and deployment pipeline:
*   `build.sh`: Automatically compiles `llama-server` from source using CMake, pulls Python dependencies, and downloads the 3 GB Gemma GGUF file. It utilizes Docker buildx to compile a native `linux/amd64` manifest even when run on Apple Silicon hosts.
*   `run_local.sh`: Dynamically mounts local `/input/tasks.json` and output directories, injecting environment variables for container testing.
*   `push_ghcr.sh`: Standardizes the automated login, tagging, and uploading process to the GitHub Container Registry (`ghcr.io`), making the package public for the grader to pull.



