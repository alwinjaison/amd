# PROJECT RULES — AMD Hackathon ACT II, Track 1 (Token-Efficient Agent)

> **This file is LAW for every coding agent working in this repo.**
> Every code change must be checked against these rules before it is written.
> If a proposed change violates any rule marked ⛔, STOP and flag it instead of writing it.
>
> Document precedence when sources conflict:
> `docs/instructions.md` (official submission guide) > `docs/AMD_HACKATHON_TRACK1_KNOWLEDGE_BASE.md` > `docs/amd-hackathon-track1-routing-research-2026-07-07.md` (background research only).
> This file encodes the resolved, verified interpretation — when in doubt, follow this file.

---

## 1. WHAT WE ARE BUILDING

A **general-purpose AI agent**, packaged as a **Docker image**, that answers a batch of
natural-language tasks across **8 categories** while spending the **fewest possible
Fireworks API tokens**:

1. Factual knowledge  2. Mathematical reasoning  3. Sentiment classification
4. Text summarisation  5. Named entity recognition  6. Code debugging
7. Logical/deductive reasoning  8. Code generation

The agent must be **genuinely capable and general** — evaluation uses unseen prompt
variants of these categories.

---

## 2. HOW WE ARE SCORED (drives every decision)

1. **Accuracy gate:** an LLM-judge scores every answer. Below the threshold →
   **excluded from the leaderboard entirely.**
2. **Token ranking:** all submissions that pass the gate are ranked **ascending by
   total tokens recorded by the judging proxy**. Fewest tokens wins.

**Optimization target (memorize this):**
> Clear the accuracy gate **with a safety margin**, then minimize Fireworks tokens
> ruthlessly. Accuracy above the gate is worth NOTHING. Tokens are everything after
> the gate.

**Priority order for every design/routing decision:**
> pass accuracy gate -> finish under 10 minutes -> among passing runs, use fewest Fireworks tokens

### Token facts every agent must internalize
- Rank is by token **COUNT**, not dollar cost. A 26B and a 31B model producing
  same-length answers record the **same** score impact. Choose remote models by
  **accuracy per output token**, never by price.
- **Every input AND output token of every Fireworks call is counted** — including
  reasoning/"thinking" tokens. `gemma-4-26b-a4b-it` has a configurable thinking
  mode: **thinking must be disabled/suppressed** on remote calls unless measurement
  proves a category needs it to pass the gate.
- Local/in-container compute (any model or code we run ourselves) costs **ZERO** tokens.
- **Gemma bonus reality:** the $1,000 Google DeepMind prize is for the *best use* of
  Gemma via Fireworks — a judged award, NOT automatic. Using a Gemma model for the
  remote path makes us eligible; it does not make us winners. Never justify a design
  decision with "the bonus is already won."
- Never trade a rule violation for a token saving — an invalid submission scores nothing.

---

## 3. LOCAL vs REMOTE — THE DEFINITIVE MODEL (misunderstanding this killed a week for other teams)

At evaluation, the judges pull our image and run it on **their** machine, giving it
ONLY: `/input/tasks.json` + the three env vars + 10 minutes. **Nothing else exists.**

```
Judges' machine
└── runs OUR container
    ├── /models/local.gguf   ← baked in by US at build time → answers = 0 tokens
    └── HTTPS to FIREWORKS_BASE_URL → answers = tokens counted
```

- **"Local model" = a model file baked INSIDE the Docker image**, run in-process
  (llama.cpp — a library call, no server, no URL). The judges never see it, replace
  it, or count its tokens. This is the ONLY local model that exists at scoring time.
- **Officially confirmed (organizer clarification, 2026-07-08):** local-model answers
  count fully toward accuracy; only tokens through `FIREWORKS_BASE_URL` count toward
  the token score; a correct local answer is "the best possible outcome for ranking."
  No model runtime is pre-installed in the grading env — weights must be bundled in
  the image (which is exactly what we do).
- ⛔ **The AMD Developer Cloud instance is a DEVELOPMENT tool only** (practice,
  calibration, benchmarking). It is NEVER a runtime dependency. Code that calls any
  self-hosted endpoint (AMD instance, ngrok, any external URL) at evaluation time
  bypasses the judging proxy = rule violation = spoiled submission.
- ⛔ No proprietary APIs anywhere in the agent (Claude/GPT/Gemini are out of scope).

### The answer hierarchy (always try cheapest first)
1. **Programmatic / deterministic (free, exact):** execute generated code against
   tests, evaluate arithmetic, brute-force constraint puzzles. Note: solvers (sympy,
   z3, itertools) cannot read natural language — the **local** model does the
   NL→expression/constraints translation, never a remote model.
2. **Baked local LLM (free):** easy language tasks — sentiment, NER, summarisation,
   simple factual.
3. **Remote, smallest sufficient (counted):** only what steps 1–2 cannot answer at
   gate-passing quality.

---

## 4. ⛔ THE CONTAINER CONTRACT (non-negotiable, breaks = invalid submission)

The scored artifact is a Docker image pushed to a **public registry** (GHCR / Docker Hub).

| Rule | Requirement |
|---|---|
| Input | On startup, read `/input/tasks.json` — JSON array of `{"task_id": str, "prompt": str}` |
| Output | Before exiting, write `/output/results.json` — JSON array of `{"task_id": str, "answer": str}` |
| Output validity | Must be **valid JSON** and contain an answer for **every** task_id. Malformed output scores ZERO. |
| Exit code | `0` on success, non-zero on failure |
| Runtime | **Hard cap: 10 minutes total** for the entire task set |
| Image size | **≤ 10 GB compressed** — larger images are rejected before pulling |
| Submissions | Rate-limited to **10 per hour per team** |

**Robustness corollary (always enforce in code):** the container must NEVER exit
without writing `/output/results.json`. Top-level guard: on any failure or
approaching-timeout, write best-effort answers for every task_id and exit 0. A wrong
answer might still pass the judge; a missing file scores zero.

### Official failure statuses (each maps to a rule above)
| Status | Meaning / our defense |
|---|---|
| `PULL_ERROR` | Image not public OR missing **linux/amd64 manifest** (this IS the "Image Architecture requirement") — we build amd64; verify pull from a clean machine |
| `IMAGE_TOO_LARGE` | >10GB compressed — we're at ~4.4GB |
| `RUNTIME_ERROR` | Container exited non-zero — top-level guard exits 0 always |
| `TIMEOUT` | >10 min — watchdog + adaptive degrade + hard `os._exit(0)` after flush (a lingering llama.cpp worker thread must never block interpreter shutdown) |
| `OUTPUT_MISSING` | Exited cleanly but never wrote results.json — output written in `finally`, dir auto-created |
| `INVALID_RESULTS_SCHEMA` | Every entry must be an object with `task_id` AND `answer` — we write exactly that |
| `MODEL_VIOLATION` | Called a model not in ALLOWED_MODELS — role matcher only picks from the env list |
| `ACCURACY_GATE_FAILED` | Below judge threshold — calibrate local routing conservatively |

Note: `ZERO_API_CALLS` is an informational flag, NOT a failure — an agent that
answers everything locally (zero Fireworks calls) is officially valid. That is
the theoretical optimum: gate-passing accuracy at 0 tokens.

### ⛔ Task volume is UNKNOWN — never assume a count
- `/input/tasks.json` is a JSON array of **arbitrary length**. The `t1`/`t2` shown in
  the docs are illustrative only; evaluation inputs are intentionally omitted.
- **8 capability categories ≠ 8 questions.** Each category may have many prompts, and
  the distribution across categories is unknown.
- Code must scale to any N: iterate the array, never hardcode counts or task_ids,
  pre-fill a fallback answer for every task_id read, and let the deadline watchdog
  budget time dynamically.
- Large-N consequence: local CPU inference is ~sequential (≈8s/task at 18 tok/s), so
  a big task set can exceed the 10-minute budget on the local path alone. The agent
  must degrade gracefully — when the remaining-time-per-remaining-task gets tight,
  shift work to fast remote calls or fallbacks rather than timing out with unanswered
  tasks. Token cost is worthless if the run never finishes.

---

## 5. ⛔ ENVIRONMENT VARIABLES (never hardcode, never bundle)

The harness injects these at runtime. Code MUST read them from the environment:

```python
import os
api_key  = os.environ["FIREWORKS_API_KEY"]    # harness's key — NEVER use our own key in the image
base_url = os.environ["FIREWORKS_BASE_URL"]   # judging proxy — ALL Fireworks calls go through this
models   = os.environ["ALLOWED_MODELS"].split(",")  # the ONLY model IDs we may call
```

- ⛔ **Never** hardcode an API key, base URL, or model ID in submitted code paths.
- ⛔ **Never** bundle a `.env` file, secrets, or credentials into the Docker image.
- ⛔ **Never** call any endpoint other than `FIREWORKS_BASE_URL` for remote inference.
- ⛔ **Never** call a model not listed in `ALLOWED_MODELS`.
- Model selection matches against whatever `ALLOWED_MODELS` contains **at runtime**
  (exact ID strings/prefixes through the proxy may differ from the published names) —
  match by substring/capability, fail safe to a working model, never `next(...)` that
  can raise StopIteration.
- A local `.env` is fine for development ONLY — gitignored and dockerignored.

### Published Track 1 model list (confirmed 2026-07-07 — reference for routing design)
| Model | Role we assign it |
|---|---|
| `gemma-4-26b-a4b-it` | **Default remote** — MoE, 3.8B active: fast, terse, Gemma-bonus eligible. Disable thinking mode. |
| `kimi-k2p7-code` | Code debugging / code generation escalations |
| `gemma-4-31b-it` | Hard reasoning escalations |
| `gemma-4-31b-it-nvfp4` | Alternate 31B (quantized) — benchmark vs the above, prefer whichever is accurate in fewer output tokens |
| `minimax-m3` | Last resort only — long-context/multimodal, likely verbose (verbosity = tokens) |

These role assignments are hypotheses — **revalidate with measured tokens + accuracy**
once the eval loop exists. The list here is reference knowledge; code still reads the
env var.

---

## 6. ⛔ INTEGRITY RULES

- **No hardcoded answers. No answer caching keyed to known prompts.** Evaluation uses
  unseen variants; hardcoding both fails and disqualifies.
- Prompt templates, few-shot examples, and routing heuristics per *category* are fine.
  Lookup tables keyed to *specific benchmark questions* are not.

---

## 7. TOKEN ECONOMY RULES (apply to every Fireworks call)

1. **Free paths first.** Follow the answer hierarchy (section 3). A task goes remote
   only when programmatic + local-LLM paths can't clear the gate for it.
2. **Smallest sufficient model** — per the role table in section 5, validated by
   measurement.
3. **Terse prompts.** No verbose system prompts, no redundant instructions, no
   unnecessary few-shot examples on remote calls. Every input token is scored.
4. **Cap output.** Always set a tight, category-appropriate `max_tokens`. Instruct
   models to answer directly. Suppress thinking/reasoning output unless measurement
   proves the category needs it.
5. **No speculative calls.** Never call remote "just to compare" or ensemble remote
   models at eval time. One remote call per escalated task, retried only on hard failure.
6. Measure it: any change to prompts/routing must be justified with measured token
   counts and accuracy from the eval loop, not vibes.

---

## 8. PERFORMANCE RULES (the 10-minute wall)

- ⛔ **Grading environment (official, 2026-07-08): 4 GB RAM, 2 vCPU.**
  - Model class: 2B–3B 4-bit fits comfortably; a 7B 4-bit fills ALL of RAM and is
    forbidden. Our Llama 3.2 3B Q4_K_M (2.0GB) is validated.
  - Qwen3.5 4B Q4_K_M is **rejected** for the submitted agent. Under the official
    2 vCPU / 4 GB limit it took 553s for only 10 local tasks in a probe, so it
    cannot safely finish unknown hidden batches under the 10-minute cap.
  - llama.cpp MUST run with explicit `n_threads=2` (`config.LOCAL_THREADS`) —
    `os.cpu_count()` sees the host's cores inside a cgroup-limited container and
    over-threading thrashes.
  - Measured under `--cpus=2 --memory=4g`: **~8.5 tok/s warm, ~42s model load**
    (~9s per local task; the load alone is 7% of the budget). Dev-machine numbers
    (18 tok/s) are NOT valid for budgeting.
  - Always benchmark/dress-rehearse with `docker run --cpus=2 --memory=4g`.
- Local llama.cpp inference is CPU-bound and effectively sequential — budget it.
  Remote calls must be **async/concurrent** (bounded semaphore).
- Every remote call has a **timeout** and bounded retry (small count, no exponential
  backoff that eats the budget).
- Maintain a **global deadline watchdog**: as the cap approaches, degrade gracefully
  (fallback answers for the remainder) and flush `/output/results.json` in time.
- Account for model load time (llama.cpp loading a ~2GB GGUF takes tens of seconds).

---

## 9. ARCHITECTURE PRINCIPLES

- Core pattern: **cascade router** — `task → categorize (local, free) → answer
  hierarchy (section 3) → escalate only on demonstrated need`.
- Routing/classification/confidence logic runs **locally always**; never spend remote
  tokens deciding where to route.
- The local model is an in-process llama.cpp call; the remote path is the standard
  `openai` SDK pointed at `FIREWORKS_BASE_URL`. No other providers, no other SDKs.
- Keep it minimal: every new dependency must earn its place and its image weight.
- Everything configurable (thresholds, per-category model roles, max_tokens caps)
  lives in `src/config.py` — no scattered magic numbers.

---

## 10. DEVELOPMENT & REPO RULES

- Dev machine is Windows 11 / PowerShell; the container is Linux. Use `/input/...`,
  `/output/...` paths exactly as specified inside the container.
- ⛔ **Never commit model weights (GGUF etc.) to git.** The model is downloaded at
  Docker build time (pinned URL + checksum) or copied from a local download that is
  gitignored.
- Maintain the **local mock harness** (`harness/run_local.py` + sample tasks covering
  all 8 categories) so the full contract is testable offline.
- `docker build` and `docker run` must work end-to-end from the README at all times.
- `llama-cpp-python` needs build tools or a prebuilt wheel — `python:*-slim` alone
  will not compile it; handle this in the Dockerfile deliberately.
- Repo must be **public** at submission, with README covering: what it does, setup, usage.
- ⛔ Never commit: API keys, `.env`, model weights, scratch files, screenshots.
- Test every change against the mock harness before calling it done; report real results.

---

## 11. KNOWN UNKNOWNS (verify before relying on)

- ~~ALLOWED_MODELS~~ — **RESOLVED 2026-07-07**, see section 5 table.
- Exact accuracy-gate threshold — unknown; build margin, don't shave quality to save tokens.
- ~~Judges' machine hardware~~ — **RESOLVED 2026-07-08: 4 GB RAM, 2 vCPU, no GPU,
  no pre-installed runtime** (see section 8).
- Task count and prompt sizes at evaluation — UNKNOWN by design (see section 4):
  any N must work; watchdog + concurrency + graceful local→remote degrade required.
- Exact model ID format the proxy expects (bare names vs `accounts/fireworks/models/...`
  prefix) — read from env, match defensively.
- Whether the proxy counts tokens uniformly across models or zero-rates anything —
  assume uniform counting; probe with paired test submissions (small-only vs large-only).
- lablab.ai form extras (video, slides, demo URL) may still be required alongside the
  Docker image — check before the deadline.

---

## QUICK PRE-FLIGHT CHECKLIST (run mentally before every commit)

- [ ] Reads `/input/tasks.json`, writes valid `/output/results.json` with ALL task_ids?
- [ ] All env vars read at runtime, nothing hardcoded, no secrets/weights in git?
- [ ] Every remote call: via `FIREWORKS_BASE_URL`, model from `ALLOWED_MODELS`,
      tight `max_tokens`, thinking suppressed, timeout set?
- [ ] Could this task have been answered by a FREE path (programmatic / local LLM)?
- [ ] No dependency on the AMD dev instance or any external URL at eval time?
- [ ] Survives worst case (API down, timeout near) and still writes output + exits 0?
- [ ] Under 10-min runtime and 10GB image budget?
