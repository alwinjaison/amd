# AMD Developer Hackathon ACT II — Track 1 Research Report
**Topic:** Hybrid token-efficient LLM routing agents (local vs. remote inference)
**Date compiled:** 2026-07-07
**Method:** Deep-research workflow — 6 search angles, 20 sources fetched, 68 claims extracted, 25 claims adversarially verified (3-vote), 15 confirmed / 10 refuted.

---

## Executive Summary

The research process surfaced **9 open-source projects** that survived adversarial verification as directly relevant to Track 1 (the brief asked for 5 — top 5 are ranked below by functional match, with 4 additional strong candidates listed as a bonus). **OmniRoute could not be verified** as an "intelligent routing product" in the sense described in the research brief — see the dedicated section below; do not treat any of its claimed architecture as fact without independent confirmation.

Track 1 itself (per lablab.ai's official event page) is described as a "beginner-friendly token-efficient routing agent" challenge, built on **AMD Developer Cloud + ROCm + the Fireworks AI API**, running July 6–11, 2026, part of a $10,000 prize pool split across three tracks.

---

## Top 5 Repositories (Ranked by Functional Match)

### 1. vLLM Semantic Router
- **URL:** https://github.com/vllm-project/semantic-router · https://vllm-semantic-router.com/
- **Stars / Activity:** ~4.8k stars, 738 forks, 1,635 commits, latest release v0.3.0 (2026-06-05). Polyglot: Go (47%), Python (19%), TypeScript (13%), Rust (10%). Actively maintained.
- **Functional Relevance Score: 10/10** — closest existing match to Track 1's exact stack and goal. Confirmed (3-0 vote) to coordinate local/open-source models (Llama, Mistral) with private/frontier remote models (Claude, ChatGPT, Gemini, DeepSeek, Qwen, Kimi, Zhipu) through one signal-driven routing layer explicitly framed as "Token Economics" — reducing wasted tokens and maximizing token value.
- **Core Problem It Solves:** Deciding, per-request, which model in a mixture (local through frontier-remote) should handle a query, to avoid spending expensive-model tokens on trivial requests.
- **Key Technical Approach:** Signal-driven decision layer (documented signal types include keyword/domain/latency/embedding-based classification, though the specific claim of "12 strategies / 16 signal families" was **refuted 0-3** and should not be repeated as fact). Has a documented, AMD-sponsored live deployment on **AMD MI300X/MI355X GPUs** running 6 specialized models across 11 routing decisions with an 8-signal priority matrix (verified 3-0 against the vLLM blog and corroborated by AMD's own developer site). Red Hat reported 48.5% token reduction / 47.1% latency reduction vs. direct vLLM inference in independent benchmarking.
- **Relevance to Track 1:** This is effectively a reference implementation of the challenge itself — AMD provides it GPU/ROCm resources directly, and AMD has published its own walkthrough ("Deploying vLLM Semantic Router on AMD Developer Cloud"). A hackathon team could fork the routing config/signal matrix rather than build a router from scratch, or study its architecture as the target pattern to reproduce at hackathon scale.
- **Limitations / Gaps:** Production-grade, multi-language codebase (Go/Rust) is heavier than a hackathon-weekend build — better as an architectural reference or partial fork (e.g., just the routing-config layer) than a full clone-and-submit. The claim about a specific tiered latency/keyword-vs-embedding pipeline was refuted, so don't assume its internal decision mechanics match documentation exactly without reading the current source.

### 2. LLMRouter (ulab-uiuc)
- **URL:** https://github.com/ulab-uiuc/LLMRouter
- **Stars / Activity:** ~2.1k stars, 203 forks, MIT license, 417+ commits, released ~Dec 2025.
- **Functional Relevance Score: 9/10** — the most literal "local vs. remote" repo found: explicitly supports local backends (Ollama, vLLM, SGLang, localhost/OpenAI-compatible) and remote providers (NVIDIA build.nvidia.com, OpenAI, Anthropic, Together AI) in the same routing layer.
- **Core Problem It Solves:** Dynamically selects the most suitable model (local or remote) per query.
- **Key Technical Approach:** Confirmed (3-0) to dynamically select models across local and remote targets. **Caveat:** more specific claims — "16+ routing strategies (KNN/SVM/MLP/matrix-factorization/Elo/graph)" and a `token_num`-based cost-aware routing field — were both **refuted** (1-2 and 0-3 respectively). Don't oversell the routing sophistication or token-cost-awareness beyond "dynamically selects a model."
- **Relevance to Track 1:** Closest structural analogue to what Track 1 literally asks for. Good starting scaffold for local-vs-remote endpoint switching logic.
- **Limitations / Gaps:** Academic/research-library feel; the specific advanced routing-strategy and token-tracking claims didn't hold up under verification, so treat it as a routing *scaffold*, not a proven cost-optimization engine — you'll likely need to add your own token-counting/cost logic on top.

### 3. RouteLLM (lm-sys)
- **URL:** https://github.com/lm-sys/RouteLLM
- **Stars / Activity:** Widely cited LMSYS/UC Berkeley + Anyscale project (ICLR 2025 paper, arXiv:2406.18665); exact current star count wasn't independently re-verified in this pass, but it's the most frequently referenced named prior-art in the space.
- **Functional Relevance Score: 8/10** — easiest pattern for a hackathon team to fork quickly.
- **Core Problem It Solves:** Routing between a "strong" (expensive) and "weak" (cheap) model pair per query.
- **Key Technical Approach:** Confirmed (3-0) — ships a `Controller` class as a drop-in OpenAI-client replacement:
  ```python
  client = Controller(
    routers=["mf"],
    strong_model="gpt-4-1106-preview",
    weak_model="anyscale/mistralai/Mixtral-8x7B-Instruct-v0.1"
  )
  ```
  Ships 4+ pretrained routers (matrix-factorization "mf" — recommended, BERT classifier, causal-LLM classifier, similarity-weighted ranking) plus a calibration utility (`routellm.calibrate_threshold`) to tune the cost/routing split. Uses LiteLLM under the hood for broad provider compatibility. **Caveat:** the widely-quoted "85% cost reduction / 95% GPT-4 quality" headline figure was explicitly **refuted (1-2)** — cite the architecture, not that statistic.
- **Relevance to Track 1:** RouteLLM even ships an explicit example (`examples/routing_to_local_models.md`) showing how to route between a local open model and a remote API — swap in an AMD MI300X/ROCm-served local model as the "weak" endpoint and Fireworks AI as the "strong" endpoint with minimal changes.
- **Limitations / Gaps:** Router training pipeline assumes you have labeled preference data to train "mf"/BERT routers — a hackathon team without time to train may need to fall back to the simpler heuristic/random router or a threshold-based proxy.

### 4. NVIDIA-AI-Blueprints/llm-router
- **URL:** https://github.com/NVIDIA-AI-Blueprints/llm-router
- **Stars / Activity:** 318 stars, 94 forks, Apache-2.0. **Reported scheduled for retirement around 2026-06-20** — essentially just before the current date.
- **Functional Relevance Score: 7/10** — strong technical pattern, but maturity/reusability docked hard for being sunset right as the hackathon runs.
- **Core Problem It Solves:** Fine-tuned routing classifier + auto-routing on cost/latency/quality tradeoffs.
- **Key Technical Approach:** Confirmed (2-1, split vote due to v1-vs-v2 branch differences) — two routing strategies: (a) intent-based routing via a small local **Qwen 1.7B** classifier mapping detected intents (`hard_question`, `chit_chat`, `image_understanding`) to specific downstream models, and (b) "auto-routing" using CLIP embeddings + a trained neural network, with configurable per-model cost values and quality thresholds (`model_costs` / `model_thresholds` in `config.yml`). Built on NVIDIA NeMo Agent Toolkit + FastAPI, OpenAI-compatible chat completions endpoint, deployable via Docker Compose.
- **Relevance to Track 1:** Best available template for the "fine-tuned routing classifier" + "OpenAI-compatible API orchestration" secondary-focus criteria. The Qwen-1.7B-as-local-classifier pattern is directly adaptable to an AMD/ROCm-served small model deciding when to escalate to Fireworks AI.
- **Limitations / Gaps:** Being retired essentially concurrent with the hackathon — treat as a read-only reference for the architecture pattern, not a dependency to build on top of long-term.

### 5. Microsoft BEST-Route
- **URL:** https://github.com/microsoft/best-route-llm (paper: arXiv:2506.22716, ICML 2025)
- **Stars / Activity:** 64 stars, 9 forks, only 4 commits on main — lightly maintained, research-grade code, not production-hardened.
- **Functional Relevance Score: 7/10** — highest technical depth of the five, but weakest maturity/reusability.
- **Core Problem It Solves:** Goes one step beyond binary local/remote routing — jointly decides *which model* and *how many samples* (best-of-n) to draw, based on estimated query difficulty.
- **Key Technical Approach:** Confirmed (3-0) — up to 60% cost reduction with <1% performance drop by tuning both model choice and sample count per query. **Caveat:** the specific claim that the router itself is a locally-run DeBERTa-v3-small classifier was **refuted (1-2)** — don't assert that exact architectural detail without checking current source.
- **Relevance to Track 1:** Useful as an algorithmic upgrade path once a basic binary router works — the "spend more compute only on hard queries" idea generalizes to "spend more remote tokens only on hard queries," a natural token-efficiency angle for judging criteria.
- **Limitations / Gaps:** Not a turnkey hackathon scaffold — treat purely as an algorithmic reference for a more sophisticated scoring function, not a fork base.

---

## Four Additional Strong Candidates (Beyond the Requested Top 5)

These didn't make the top 5 on functional match or maturity, but each offers a genuinely reusable pattern:

| Repo | What It Offers | Why It's #6–9, Not Top 5 |
|---|---|---|
| **llm-use** (github.com/llm-use/llm-use) | Orchestration toolkit mixing cloud (Claude, GPT-4o/o1) with local (Ollama, llama.cpp) providers; per-run cost tracking/breakdown. | Confirmed as provider-agnostic hybrid pass-through (2-1), but two more specific mechanism claims — a learned cosine-similarity router and a three-tier LLM+heuristic+learned-fallback architecture — were both **refuted**. It's an orchestration framework with an *optional* router, not a proven learned local/remote classifier. |
| **FrugalGPT** (github.com/stanford-futuredata/FrugalGPt, arXiv:2305.05176, TMLR 2024) | Foundational LLM-cascade theory: query→cheap model→score confidence→escalate to expensive model only if needed. | Oldest project in the set (2023); conceptual/algorithmic reference rather than a production scaffold. Still the most-cited foundational paper in this space. |
| **RouterBench** (github.com/withmartian/routerbench, arXiv:2403.12031) | Benchmark harness for evaluating routing policies — 405k+ precomputed outputs across 11 LLMs / 7 tasks, pluggable `AbstractRouter` base class, cost-vs-quality Pareto visualization. | Not a router itself — use it to *score* your own router's cost/quality tradeoff rather than as the routing agent. |
| **aurelio-labs/semantic-router** | Fast (near-zero-latency, near-zero-token) vector-similarity decision layer — makes routing decisions without invoking an LLM at all. ~3,700+ stars, MIT, actively updated (v0.1.15, 2026-05-23). | Confirmed (3-0) as a decision-layer-over-embeddings pattern, but the claim that it natively supports hybrid local(HuggingFaceEncoder/LlamaCppLLM)+remote(OpenAI/Cohere) routing via a `HybridRouteLayer` was **explicitly refuted (0-3)**. Good as a cheap pre-filter in front of your own local/remote router, not as the hybrid router itself. |

---

## OmniRoute — Verification Findings

**Bottom line: OmniRoute as described in the research brief (an "intelligent routing product/framework" comparable to the repos above) could not be verified.** Across all 25 adversarially-verified claims produced by this research pipeline, **zero surviving claims reference OmniRoute in any form** — it did not clear even the initial claim-generation bar, let alone verification. Treat everything below as **unverified/low-confidence** search-stage findings only, not confirmed facts.

### What search found (unverified, not adversarially confirmed):
- **github.com/diegosouzapw/OmniRoute** — a real, MIT-licensed, actively-released repo (frequent version tags, e.g. v3.8.43) describing itself as a "Free AI gateway, 231+ providers, RTK+Caveman token compression, smart auto-fallback, MCP/A2A." This is an **OpenAI-compatible multi-provider API gateway/proxy** — it routes across 231+ *remote* provider APIs with cost-based fallback and a claimed token-compression pipeline ("RTK + Caveman," claimed 15–95%, up to ~89.2% average token savings on mixed workloads). It runs as a local-first proxy (`http://localhost:20128/v1`) that makes client-side routing/fallback decisions.
  - **This is NOT the same thing as "local model vs. remote model inference routing"** as framed in the research brief — it's a gateway that picks among many *remote* providers/tiers (Subscription → API → Cheap → Free), not a local-vs-remote inference decision engine.
  - Star counts for this project were reported inconsistently across sources (6K–11K depending on site) — some from the project's own marketing page, not independently corroborated. Treat popularity claims skeptically.
- **Duplication/skepticism flag:** at least two more GitHub accounts (`pitbaden/omniroute`, `Maratsr11/OmniRoute1`) carry near-identical, apparently copy-pasted project descriptions to diegosouzapw's repo — a pattern consistent with forking/cloning or star-farming rather than independent implementations. This further undermines confidence in any specific "OmniRoute" popularity or uniqueness claim.
- **Name-collision risk:** a genuine, separate, peer-reviewed-style paper exists — **"OmniRouter: Budget and Performance Controllable Multi-LLM Routing"** (arXiv:2502.20576, Kai Mei et al.) — but it is spelled **"OmniRouter,"** not "OmniRoute," and is an unrelated academic project (frames routing as constrained optimization via a retrieval-augmented predictor + Lagrangian-dual optimizer, claiming 6.3% accuracy improvement / 10.15%+ cost reduction over baselines). **Do not conflate this with the GitHub "OmniRoute" gateway** — they are different projects with similar names.

### Comparison vs. the verified repos
Because no claim about "OmniRoute" survived verification, a rigorous side-by-side comparison against the 9 verified repos above cannot be responsibly produced. What can be said directionally, based only on the unverified search-stage description of `diegosouzapw/OmniRoute`:
- It targets a **different problem** (multi-provider remote gateway + token compression) than Track 1's **local-vs-remote inference decision** problem that vLLM Semantic Router, LLMRouter, and RouteLLM directly address.
- Its token-savings mechanism (prompt/response compression) is complementary to, not competitive with, model-selection routing — a hackathon team could theoretically combine a compression layer with a local/remote router, but this is a novel combination, not something OmniRoute itself demonstrates.

### Gap / Opportunity for a Hackathon Solution
Since no credible, verified "OmniRoute"-style product exists that solves Track 1's exact problem end-to-end at hackathon scale, the clearest opportunity is:
1. Fork **RouteLLM**'s `Controller` pattern (simplest, most hackathon-friendly) or **LLMRouter**'s local/remote endpoint abstraction as the routing scaffold.
2. Point the "weak/local" endpoint at an AMD MI300X/ROCm-served small model and the "strong/remote" endpoint at Fireworks AI, matching the hackathon's actual stack.
3. Optionally layer in a token-compression step (the *idea* behind OmniRoute's RTK+Caveman claims, independently reimplemented) to compound savings beyond model-selection alone.
4. Use **RouterBench** to benchmark the resulting router's cost/quality tradeoff for the submission writeup.

---

## Key Open Questions (Flagged, Not Resolved)
- Is "OmniRoute" a real but obscure/unindexed product, an internal codename, a rebranding of one of the verified repos, or simply nonexistent? Research found zero evidence either way — this should be treated as an open question, not assumed either way.
- NVIDIA-AI-Blueprints/llm-router is reportedly being retired (~2026-06-20) — check for an announced successor blueprint before depending on it.
- How much retraining/fine-tuning would RouteLLM's or NVIDIA's pretrained routers need to generalize to a novel hackathon task domain not covered by their shipped training data?

## Research Process Caveats
- This report reflects a pre-verified claim set (3-vote adversarial verification); several specific quantitative sub-claims were explicitly refuted during verification and are flagged inline above rather than silently omitted — don't re-cite the refuted figures as fact even though their parent repos are otherwise well-verified.
- 9 distinct projects survived verification, more than the 5 requested — top 5 ranked by functional match per the brief's own criteria, with 4 more listed as bonus candidates.
