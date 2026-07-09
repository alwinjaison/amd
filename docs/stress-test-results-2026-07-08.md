# Stress Test Results - 2026-07-08

Purpose: test the Track 1 agent under submission-like conditions with four task
batches of increasing complexity.

Runtime used:

```powershell
docker run --rm --cpus=2 --memory=4g `
  -v "${PWD}\input:/input" -v "${PWD}\output:/output" `
  --env-file .env `
  -e FIREWORKS_BASE_URL=https://api.fireworks.ai/inference/v1 `
  -e ALLOWED_MODELS="accounts/fireworks/models/glm-5p2,accounts/fireworks/models/kimi-k2p7-code,accounts/fireworks/models/gpt-oss-120b,accounts/fireworks/models/minimax-m3" `
  token-optimization:latest
```

Notes:
- The Docker image tested was `token-optimization:latest`, same image ID as
  `rahwulkumar/tk1-agent:v2` locally.
- Host Python is not submission-accurate unless `llama_cpp` is installed. The
  initial non-Docker run fell back to remote-only. Docker is the valid result.
- Dev Fireworks models are stand-ins for the evaluation proxy roles. Gemma 4 eval
  models are not available through the personal dev key.

## Summary

| Test file | Tasks | Runtime | Remote calls | Fireworks tokens | Judge accuracy |
|---|---:|---:|---:|---:|---:|
| `harness/stress_01_easy.json` | 8 | 59.8s | 3 | 220 | 7/8 (88%) |
| `harness/stress_02_medium.json` | 12 | 81.3s | 5 | 694 | 11/12 (92%) |
| `harness/stress_03_hard.json` | 16 | 143.4s | 4 | 479 | 12/16 (75%) |
| `harness/stress_04_load.json` | 20 | 105.3s | 6 | 511 | 16/20 (80%) |
| **Total** | **56** | **389.8s separate runs** | **18** | **1904** | **46/56 (82%)** |

Separate-run runtime includes four cold local-model loads. A single combined run
would amortize the load once, but it would still spend local generation time on
many local-routed tasks.

## Per-Test Findings

### 1. Easy

Docker result:
- 8/8 answered
- 5 local answers
- 3 remote calls
- 166 prompt tokens + 54 completion tokens = 220 total
- Judge: 7/8

Failure:
- `easy_fact_1`: remote answer was factually true but too thin for the expected
  key points. It said a database index speeds retrieval, but omitted storage/write
  overhead tradeoff.

Interpretation:
- Factual prompts are currently too terse for the dev judge when the expected
  answer has multiple key points.

### 2. Medium

Docker result:
- 12/12 answered
- 7 local answers
- 5 remote calls
- 333 prompt tokens + 361 completion tokens = 694 total
- Judge: 11/12

Failure:
- `med_code_1`: local code generation produced `count_words`, but stripped
  punctuation only from the whole text, not from each word.

Interpretation:
- Current code verifier only checks that code compiles/runs. It does not validate
  behavioral specs. This accepts plausible but wrong local code.

### 3. Hard

Docker result:
- 15/16 answered
- 4 remote calls
- 241 prompt tokens + 238 completion tokens = 479 total
- Judge: 12/16

Failures:
- `hard_fact_2`: remote factual answer was broadly correct but omitted
  recursive/authoritative DNS lookup detail expected by the judge.
- `hard_ner_2`: local NER over-extracted `TSMC executives` as a person and omitted
  `Computex` as an organization.
- `hard_debug_1`: local code-debug answer included an incorrect first code block
  (`return target in d`) before a correct alternative using `d.values()`.
- `hard_logic_1`: hard remote model returned empty output twice; result remained
  fallback `Unable to answer.`

Interpretation:
- Factual answers need slightly richer prompts or category caps.
- NER needs a validator for missing/extra entities.
- Code-debug local acceptance is unsafe when the answer contains multiple
  alternatives or when no behavioral test is generated.
- Empty hard-model responses need fallback to another model/role before giving up.

### 4. Load

Docker result:
- 20/20 answered
- 6 remote calls
- 334 prompt tokens + 177 completion tokens = 511 total
- Judge: 16/20

Failures:
- `load_sent_3`: local sentiment answer labelled negative correctly, but did not
  explicitly cite sarcasm. This may be a strict-judge issue.
- `load_ner_1`: local NER omitted the date `June 21, 2024`.
- `load_debug_1`: local code-debug answer used `max(nums)` but failed to explain
  the all-negative-list bug clearly enough for the judge.
- `load_debug_2`: local code-debug answer included a wrong first code block
  returning a list, then a correct alternative. The judge marked it incorrect.

Interpretation:
- Local sentiment is mostly reliable, but sarcasm prompts should mention sarcasm.
- Local NER misses dates when the prompt asks generally for entities rather than
  explicitly listing date/person/org/location.
- Code-debug should reject multi-alternative local answers and/or run targeted
  tests extracted from the prompt.

## Main Failure Classes

1. **Code verification is too weak.**
   - Compile/run-only verification accepts wrong code.
   - Multiple code blocks or "or" alternatives can include a wrong first answer.
   - Biggest fix: for local code/debug, extract one code block and run generated
     task-specific smoke tests when possible; otherwise escalate to Kimi.

2. **NER needs deterministic validation.**
   - If the prompt contains date-like spans and the answer lacks a Date label, fall
     back to remote.
   - If answer labels generic phrases like "executives" as Person, fall back or
     post-filter.

3. **Factual answers are sometimes too terse for the judge.**
   - The remote prompt says concise, but expected answers sometimes include two or
     three key points.
   - Fix by changing factual system prompt from "concise" to "2-3 key points, no
     filler" and retesting token impact.

4. **Hard model empty-answer path is unsafe.**
   - `gpt-oss-120b` returned empty content for one logic task.
   - Fix by fallbacking empty hard-role responses to default/minimax before writing
     fallback.

5. **Output tokens can still be reduced.**
   - Local verbose output is free, but remote medium batch used 361 completion
     tokens from only 5 remote calls.
   - Factual/summarisation/code prompts should request direct answers without
     Markdown where possible.

## Next Fix Order

1. Add local-output validators for code/debug and NER.
2. Add hard-role empty-answer fallback.
3. Tune factual prompt to include key points without large verbosity.
4. Add deterministic math/logic solvers for simple arithmetic and finite puzzles.
5. Re-run these same four files and compare accuracy/tokens.
