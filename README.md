# Token Optimization - AMD Hackathon ACT II Track 1

Batch agent for the Track 1 scoring harness. It reads `/input/tasks.json`, answers
every task, writes `/output/results.json`, and exits 0. Passing submissions are
ranked by Fireworks token usage, so the runtime uses zero-token routing,
deterministic solvers, validators, and tiered Fireworks fallbacks.

## Runtime Contract

The judging harness injects all remote-inference configuration at runtime:

- `FIREWORKS_API_KEY`
- `FIREWORKS_BASE_URL`
- `ALLOWED_MODELS`

The image must never hardcode a model ID or call outside `FIREWORKS_BASE_URL`.
`ALLOWED_MODELS` is parsed at startup and every selected model is chosen from that
list.

## Model Roles

Model roles are resolved by substring matching against `ALLOWED_MODELS`:

| Role | Patterns | Used for |
| --- | --- | --- |
| `default` | `26b-a4b`, `glm` | factual, math, sentiment, NER, summarisation |
| `code` | `kimi`, `code` | code generation and debugging |
| `hard` | `31b-it`, `gpt-oss` | hard logic and origin/history factual prompts |
| `minimax` | `minimax` | last-resort fallback |

Local development uses stand-ins because the eval Gemma models are only reachable
through the judging proxy:

```text
accounts/fireworks/models/glm-5p2
accounts/fireworks/models/kimi-k2p7-code
accounts/fireworks/models/gpt-oss-120b
accounts/fireworks/models/minimax-m3
```

Optional overrides are accepted only when the requested value exactly appears in
`ALLOWED_MODELS`:

- `MODEL` overrides every role.
- `MODEL_DEFAULT` or `MODEL_CHEAP` overrides `default`.
- `MODEL_CODE` overrides `code`.
- `MODEL_HARD` or `MODEL_STRONG` overrides `hard`.
- `MODEL_MINIMAX` or `MODEL_FALLBACK` overrides `minimax`.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Put your dev Fireworks key in `.env`. Do not commit `.env`.

## Local Verification

```powershell
python scripts/check_router.py
python -m compileall src harness scripts
python harness\run_local.py harness\eval_tasks.json
python harness\evaluate.py harness\eval_tasks.json output\results.json
```

Additional challenge fixtures used for regression:

```powershell
python harness\run_local.py harness\challenge_01_misroute.json
python harness\evaluate.py harness\challenge_01_misroute.json output\results.json
python harness\run_local.py harness\challenge_02_local_traps.json
python harness\evaluate.py harness\challenge_02_local_traps.json output\results.json
python harness\run_local.py harness\challenge_03_format_discipline.json
python harness\evaluate.py harness\challenge_03_format_discipline.json output\results.json
python harness\run_local.py harness\challenge_04_gauntlet.json
python harness\evaluate.py harness\challenge_04_gauntlet.json output\results.json
```

Profile token behavior for the currently allowed models:

```powershell
python scripts\profile_models.py
```

## Docker

The default judged image is lean and remote/deterministic-first. It does not bake
the optional local GGUF model into the image.

```powershell
docker build -t token-optimization .

docker run --rm `
  -v "${PWD}\input:/input:ro" `
  -v "${PWD}\output:/output" `
  -e FIREWORKS_API_KEY="$env:FIREWORKS_API_KEY" `
  -e FIREWORKS_BASE_URL="https://api.fireworks.ai/inference/v1" `
  -e ALLOWED_MODELS="accounts/fireworks/models/glm-5p2,accounts/fireworks/models/kimi-k2p7-code,accounts/fireworks/models/gpt-oss-120b,accounts/fireworks/models/minimax-m3" `
  token-optimization
```

For evaluation, replace the local stand-in `ALLOWED_MODELS` with the exact value
injected by the harness.

## CI Image

`.github/workflows/docker.yml` builds and pushes a linux/amd64 image to:

```text
ghcr.io/<owner>/amd-track1:latest
ghcr.io/<owner>/amd-track1:<commit-sha>
```

The workflow ignores docs, harness fixtures, and local output changes.

## Current Strategy

- Regex router: zero-token category selection.
- Deterministic solvers: high-confidence math, logic, sentiment, and summary traps.
- Remote calls: async Fireworks client through `FIREWORKS_BASE_URL`.
- Validators: code smoke tests, NER normalization, and summary format checks.
- Fallbacks: routed model first, then role-based alternates, keeping output valid.

The optional `src/local.py` llama.cpp path remains for experiments, but local LLM
categories default to disabled after the previous accuracy-gate failure.
