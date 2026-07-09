# AMD Developer Hackathon: ACT II — Track 1 Complete Knowledge Base
> This document is the full reference for everything known about this hackathon.
> It is intended as context for Claude Code. It does NOT prescribe what to build.

---

## 1. HACKATHON OVERVIEW

- **Name:** AMD Developer Hackathon: ACT II
- **Host platform:** lablab.ai (submission, registration, leaderboard)
- **Organizer:** AMD + lablab.ai
- **Format:** Fully online
- **Dates:** July 6–11, 2026 (5 days)
- **Total prize pool:** $21,000 (including Google DeepMind Gemma bonuses)
- **Registration:** lablab.ai + AMD AI Developer Program sign-up required

---

## 2. TRACK 1 — FULL SPECIFICATION

### 2.1 Track Name
**Hybrid Token-Efficient Routing Agent** (labeled Beginner)

### 2.2 Core Objective
Build an AI agent that completes a set of benchmark tasks using the **fewest possible API tokens** without falling below an acceptable output accuracy threshold.

The agent must, for every task:
1. Receive an incoming task (format/domain revealed at kickoff on July 6)
2. Decide in real time whether to route it to a **local model** (running on AMD Cloud) or a **remote model** (via Fireworks AI API)
3. Return a correct answer

The routing intelligence — not raw compute power — is what is being judged.

### 2.3 What "Local" and "Remote" Mean

#### Local Model
- A small open-source model (e.g., 7B–13B parameters) that **you deploy yourself** on your AMD Developer Cloud instance using vLLM
- Called "local" because YOU are running it on YOUR allocated AMD GPU — it is not someone else's API
- Token cost: **ZERO** — local model calls are completely free and not counted in scoring
- Constraint: must fit within the **standardized scoring environment's** hardware limits (revealed at kickoff); safe assumption is 7B–13B range

#### Remote Model
- Large open-source model hosted by **Fireworks AI** (e.g., Llama 3.1 70B, DeepSeek V4 Pro, Mixtral 8x22B, Qwen 72B)
- Called by making an HTTP request to the Fireworks AI API endpoint
- Token cost: **COUNTED** — every input + output token consumed in Fireworks API calls is tallied and used in scoring
- Paid from your $50 Fireworks AI credit allocation

#### Critical Clarification
Claude, Gemini, GPT-4, and other proprietary commercial APIs are **NOT** part of this hackathon. Only open-source models via AMD (local) or Fireworks AI (remote) are in scope.

### 2.4 Scoring Mechanism

Scoring is **leaderboard-based**, combining two metrics:

| Metric | What it measures | Goal |
|--------|-----------------|------|
| Output accuracy | Correctness of answers vs hidden ground truth | Maximize |
| Token count | Total tokens sent to and received from Fireworks AI API across all tasks | Minimize |

There is no published explicit formula (e.g., accuracy / tokens). The leaderboard ranks participants such that higher accuracy AND lower token count together produce a better rank. If two teams tie on accuracy, the one with fewer API tokens wins. If two teams tie on tokens, the one with higher accuracy wins.

Local model tokens are **not counted at all**. Prompt-based and fine-tuned approaches are scored identically — only token count and output accuracy matter.

### 2.5 Standardized Scoring Environment

Every submission is evaluated on a **single standardized AMD environment**, not on the participant's own AMD instance.

- You can develop and test on any hardware you have access to
- Final scoring runs on AMD's standardized environment only
- The exact hardware specs of this environment are revealed at kickoff
- Local models must be sized to run within those constraints
- Routing intelligence wins over raw compute power — you cannot win by using a bigger local model than the environment supports

### 2.6 Tasks
- The exact tasks (domain, format, difficulty distribution) are **revealed at the kickoff on July 6**
- Tasks are a fixed benchmark set (not dynamic/random)
- Your agent must process all of them automatically

### 2.7 Allowed Approaches
Both prompt-based and fine-tuned approaches are explicitly permitted and scored identically:
- You may prompt-engineer your routing logic
- You may fine-tune a small model to act as the router
- You may fine-tune the local model itself for better accuracy
- Any combination of the above

---

## 3. INFRASTRUCTURE AVAILABLE

### 3.1 AMD Developer Cloud

| Property | Detail |
|----------|--------|
| GPU | AMD Instinct MI300X |
| VRAM | 192 GB |
| Cost | $1.99/hr |
| Credit | $100 AMD Developer Cloud (new AMD AI Developer Program members) |
| Usable hours | ~50 hours at standard rate |
| OS | Ubuntu 24.04 |
| Access | SSH with key pair |
| Pre-built image | vLLM Quick Start (Docker container with vLLM + ROCm pre-installed, zero setup) |
| Inference server | vLLM — exposes an OpenAI-compatible API at `http://<instance-ip>:8000/v1` |

The MI300X is the only GPU capable of running Llama 3.1 405B on a single node. For inference serving, vLLM on MI300X achieves approximately 1.5× higher throughput than other setups.

**Registration note:** $100 AMD credits require signing up for the AMD AI Developer Program. This is a manual 2–3 day approval process, separate from lablab.ai registration. Credits for participants who registered before July 2 are available on day one; late sign-ups receive credits from July 7 onward.

### 3.2 Fireworks AI API

| Property | Detail |
|----------|--------|
| Credit | $50 Fireworks AI credits (all participants) |
| Base URL | `https://api.fireworks.ai/inference/v1` |
| API compatibility | OpenAI-compatible (drop-in replacement) |
| Models available | 100+ open-source models including Llama, DeepSeek, Qwen, Mixtral, Gemma, Kimi, GLM |
| Notable models | Llama 3.1 70B, Llama 3.1 405B, DeepSeek V4 Pro, Mixtral 8x22B, Qwen 72B/110B |
| Fine-tuning | Supported — LoRA and full-parameter fine-tuning with one-click deployment |
| Batch inference | Available at 50% of serverless rates |
| Token pricing | Varies by model; $0.20–$0.90 per 1M tokens approximately |

Fireworks AI uses the same API interface as OpenAI. Code that calls OpenAI models can be pointed at Fireworks AI by changing only the `base_url` and `api_key`.

### 3.3 ROCm (Software Stack)
- AMD's open-source GPU computing stack (equivalent role to NVIDIA's CUDA)
- Fully supports PyTorch, vLLM, LangChain, CrewAI, AutoGen, HuggingFace Transformers
- The vLLM Quick Start image on AMD Cloud has ROCm pre-configured — no manual setup needed
- Frameworks: LangChain, CrewAI, AutoGen all work natively

---

## 4. API USAGE PATTERN

Both the local model and Fireworks AI use the same OpenAI SDK interface:

```python
import openai

# LOCAL MODEL — tokens NOT counted
local_client = openai.OpenAI(
    base_url="http://<YOUR_AMD_INSTANCE_IP>:8000/v1",
    api_key="none"  # vLLM doesn't require a real key
)
local_response = local_client.chat.completions.create(
    model="<model-name-you-loaded>",  # e.g. "llama-3.2-7b-instruct"
    messages=[{"role": "user", "content": task_text}]
)

# REMOTE MODEL (Fireworks AI) — tokens ARE counted
fireworks_client = openai.OpenAI(
    base_url="https://api.fireworks.ai/inference/v1",
    api_key="<YOUR_FIREWORKS_API_KEY>"
)
remote_response = fireworks_client.chat.completions.create(
    model="accounts/fireworks/models/llama-v3p1-70b-instruct",
    messages=[{"role": "user", "content": task_text}]
)
```

---

## 5. SUBMISSION REQUIREMENTS

All of the following are required in the lablab.ai submission form:

### 5.1 Submission Form Fields
| Field | Notes |
|-------|-------|
| Project Title | Required |
| Short Description | Required |
| Long Description | Required |
| Technology & Category Tags | Required |
| Cover Image | Required |
| Video Presentation | Required |
| Slide Presentation | Required |
| Public GitHub Repository | Required — must be public |
| Demo Application Platform | Required |
| Application URL | Required — live deployed app |

### 5.2 GitHub Repository Requirements
- Must be **public**
- Must include a `README.md` with:
  - What the project does
  - Setup instructions
  - Usage instructions
- Application must be runnable following those instructions

### 5.3 Containerization (Critical)
- **All submissions must be containerized** — no exceptions
- A `Dockerfile` is mandatory
- The Docker container must produce a runnable application
- `docker build` and `docker run` must work end to end from the README

### 5.4 Live Demo URL
- A publicly accessible URL to a running instance of the app is required
- This can be hosted on AMD Developer Cloud (using AMD credits), Railway, Render, Fly.io, Hugging Face Spaces, or any cloud provider
- The URL must be live at submission time

---

## 6. JUDGING — TRACK 1 SPECIFIC

- Judging is **leaderboard-based only** — no panel of judges for Track 1
- Score = function of (output accuracy) and (total Fireworks API token count)
- Higher accuracy = better
- Fewer tokens = better
- Local model usage does not affect the token score at all

---

## 7. PRIZES — TRACK 1

| Place | Prize |
|-------|-------|
| 1st | $2,500 |
| 2nd | $1,500 |
| 3rd | $1,000 |

**Bonus — Google DeepMind Gemma Prize:**
- Best use of Gemma model via Fireworks AI in Track 1: **$1,000 extra**
- Gemma models are available via Fireworks AI API (open-source, from Google DeepMind)
- Using Gemma for the remote model path qualifies for this bonus

---

## 8. DEVELOPMENT WORKFLOW

### Recommended End-to-End Workflow

```
1. Write code locally (your laptop / any machine)
        ↓
2. Test logic locally using mock tasks
        ↓
3. Spin up AMD MI300X instance using vLLM Quick Start image
        ↓
4. SSH into AMD instance, pull your code from GitHub
        ↓
5. Load a small model into vLLM (this becomes your "local model")
        ↓
6. Connect routing agent to both:
   - vLLM server (local — 0 tokens)
   - Fireworks AI API (remote — tokens counted)
        ↓
7. Test against sample tasks
        ↓
8. Wrap everything in Docker (Dockerfile at repo root)
        ↓
9. Deploy containerized app to get a public URL
        ↓
10. Push to public GitHub with README
        ↓
11. Submit on lablab.ai before deadline
```

### What Runs Where
| Component | Where it runs |
|-----------|--------------|
| Routing logic / agent code | AMD Cloud instance (or containerized anywhere) |
| Local model inference | AMD Cloud instance (vLLM server) |
| Remote model inference | Fireworks AI servers (API call over internet) |
| Final scoring | AMD standardized environment (automatic, run by organizers) |
| Demo / hosted app | Any cloud with public URL (AMD Cloud, Railway, Render, etc.) |

---

## 9. IMPORTANT CONSTRAINTS AND GOTCHAS

1. **Standardized scoring environment is the bottleneck.** Your local model must fit in whatever hardware limits AMD's scoring environment imposes. The exact specs are revealed at kickoff. Do not assume you can use a 70B local model — plan for 7B–13B.

2. **Token counting is only Fireworks API tokens.** Local model tokens, routing classifier tokens (if done locally), preprocessing, and any other local compute are all zero-cost from a scoring perspective.

3. **Tasks are fixed and revealed at kickoff.** You cannot design your routing logic for specific tasks before July 6. Your routing logic must be general enough to handle whatever task types appear.

4. **Both prompt-based and fine-tuned approaches score the same.** The leaderboard only sees token count and accuracy — not how elegant or complex your routing is.

5. **Containerization is non-negotiable.** A submission without a working Dockerfile will not be valid regardless of how good the agent is.

6. **AMD credits and Fireworks credits are separate pools.** AMD credits = compute for your AMD Cloud GPU instance. Fireworks credits = tokens for remote model API calls. They cannot be substituted for each other.

7. **The vLLM Quick Start image has everything pre-configured.** You do not need to install ROCm manually. Select the image in AMD Cloud and SSH in — vLLM is ready.

8. **Fireworks AI is OpenAI-API compatible.** Any library that supports OpenAI (LangChain, LlamaIndex, standard openai Python SDK) works with Fireworks AI by changing only the base URL.

9. **Registration timing matters for credits.** If not registered before July 2, AMD cloud credits may not arrive until July 7. Fireworks credits ($50) are for all participants regardless of timing.

10. **Google Gemma bonus is opt-in.** No extra work is required to qualify except using a Gemma model (via Fireworks) as the remote model. It is worth $1,000 on top of the regular prize.

---

## 10. KEY TECHNICAL TERMS GLOSSARY

| Term | Meaning |
|------|---------|
| Local model | Small open-source LLM you deploy on your own AMD Cloud GPU via vLLM |
| Remote model | Large open-source LLM called via Fireworks AI API (tokens counted) |
| vLLM | Open-source high-throughput LLM inference engine; hosts local model; exposes OpenAI-compatible endpoint |
| ROCm | AMD's GPU computing software stack (equivalent to NVIDIA CUDA) |
| AMD MI300X | The GPU in AMD Developer Cloud; 192 GB VRAM |
| Fireworks AI | Third-party LLM API hosting platform; serves 100+ open-source models; OpenAI-compatible |
| Routing agent | The core of Track 1 — code that classifies each task and decides local vs remote |
| Standardized environment | AMD's fixed hardware config used to score all Track 1 submissions |
| Leaderboard | Real-time ranking of all teams by their score formula |
| Containerization | Wrapping the entire app in Docker so it's reproducible anywhere |
| LoRA | Parameter-efficient fine-tuning method; supported by Fireworks for fine-tuned remote models |
| OpenAI-compatible API | API interface that follows the same request/response format as OpenAI's API |

---

## 11. REFERENCE LINKS

| Resource | URL |
|----------|-----|
| Hackathon page | https://lablab.ai/ai-hackathons/amd-developer-hackathon-act-ii |
| AMD Developer Cloud | https://developer.amd.com/amd-ai-developer-program |
| Fireworks AI API docs | https://docs.fireworks.ai |
| Fireworks AI models list | https://fireworks.ai/models |
| ROCm documentation | https://rocm.docs.amd.com |
| vLLM documentation | https://docs.vllm.ai |
| AMD + lablab.ai tutorial (hosting LLM) | https://lablab.ai/ai-tutorials/amd-developer-cloud-host-llm-vllm |

---

*Last updated: July 6, 2026. Task specifics will be added after kickoff.*
