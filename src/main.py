"""Entrypoint. Contract (CLAUDE.md section 4): read /input/tasks.json, write
/output/results.json with an answer for EVERY task_id, exit 0 — always.

Answer hierarchy per task (CLAUDE.md section 3, cheapest first):
  1. local model outright        (LOCAL_CATEGORIES, zero tokens)
  2. local model + verification  (LOCAL_VERIFIED_CATEGORIES, zero tokens)
  3. remote, smallest sufficient (tokens counted by the judging proxy)

A wrong answer can still pass the judge; a missing or malformed output file
scores zero. Nothing in this file may raise past main().
"""
import asyncio
import json
import os
import sys
import time

from openai import RateLimitError

from . import config, local, solvers
from .answer import generate, system_for, verify_answer
from .clients import remote_client
from .router import Route, resolve_roles, route

FALLBACK_ANSWER = "Unable to answer."


def load_tasks() -> list[dict]:
    with open(config.INPUT_PATH, encoding="utf-8") as f:
        return json.load(f)


def write_results(results: dict[str, str]) -> None:
    os.makedirs(os.path.dirname(config.OUTPUT_PATH) or ".", exist_ok=True)
    payload = [{"task_id": task_id, "answer": answer} for task_id, answer in results.items()]
    with open(config.OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)


def log(message: str) -> None:
    print(message, file=sys.stderr)


class Budget:
    """Wall-clock budget with a rolling estimate of local-task cost, so the
    agent degrades local->remote instead of timing out (CLAUDE.md section 4)."""

    def __init__(self, seconds: float):
        self.start = time.monotonic()
        self.seconds = seconds
        self.local_avg = config.LOCAL_SECONDS_ESTIMATE

    def left(self) -> float:
        return self.seconds - (time.monotonic() - self.start)

    def allows_local(self) -> bool:
        return self.left() > self.local_avg + config.LOCAL_TIME_RESERVE_SECONDS

    def record_local(self, elapsed: float) -> None:
        self.local_avg = 0.7 * self.local_avg + 0.3 * min(elapsed, 60.0)


def try_deterministic(decision: Route, prompt: str) -> str | None:
    if decision.category == "factual":
        return solvers.solve_factual(prompt)
    if decision.category == "math":
        return solvers.solve_math(prompt)
    if decision.category == "summarisation":
        return solvers.solve_summary(prompt)
    if decision.category == "sentiment":
        return solvers.solve_sentiment(prompt)
    if decision.category == "ner":
        return solvers.solve_ner(prompt)
    if decision.category == "code_debug":
        return solvers.solve_code_debug(prompt)
    if decision.category == "code_gen":
        return solvers.solve_code_gen(prompt)
    if decision.category == "logic":
        return solvers.solve_logic(prompt)
    return None


async def try_local(decision: Route, prompt: str, budget: Budget) -> str | None:
    """Free paths. Returns an answer or None to fall through to remote."""
    category = decision.category
    wants_local = category in config.LOCAL_CATEGORIES or category in config.LOCAL_VERIFIED_CATEGORIES
    if not wants_local or not local.available():
        return None
    if not budget.allows_local():
        log(f"degrade: {budget.left():.0f}s left (local avg {budget.local_avg:.0f}s) -> remote")
        return None
    started = time.monotonic()
    if category == "sentiment":
        candidate = await asyncio.to_thread(
            local.generate_consensus, system_for(category, local=True), prompt, 60,
            3, 0.7, budget.allows_local)
    else:
        candidate = await asyncio.to_thread(
            local.generate, system_for(category, local=True), prompt, decision.max_tokens,
            budget.allows_local)  # re-checked at lock acquisition — queue wait eats budget
    budget.record_local(time.monotonic() - started)
    if candidate is None:
        return None
        
    if category == "factual":
        lowered = candidate.lower()
        refusals = ["i don't know", "i do not know", "unable to answer", "cannot determine", "sorry,"]
        if any(r in lowered for r in refusals) or len(candidate) < 2:
            return None

    if category in config.LOCAL_VERIFIED_CATEGORIES:
        if not candidate or not solvers.code_runs(candidate):
            return None
        if category == "code_gen" and solvers.code_gen_validation_error(prompt, candidate):
            return None
        if category == "code_debug" and solvers.code_debug_validation_error(prompt, candidate):
            return None
        return candidate
    return candidate


def add_usage(totals: dict, usage: dict) -> None:
    totals["prompt"] += usage["prompt"]
    totals["completion"] += usage["completion"]
    totals["remote_calls"] += 1


def normalize_answer(category: str, answer: str, prompt: str = "") -> str:
    if category == "code_gen":
        code = solvers.extract_code(answer)
        if code and solvers.code_compiles(code):
            return code
    if category == "ner":
        return solvers.normalize_ner_answer(prompt, answer)
    return answer


def validation_error(category: str, prompt: str, answer: str) -> str | None:
    if category == "code_gen":
        return solvers.code_gen_validation_error(prompt, answer)
    if category == "code_debug":
        return solvers.code_debug_validation_error(prompt, answer)
    if category == "ner":
        return solvers.ner_validation_error(prompt, answer)
    if category == "summarisation":
        return solvers.summary_validation_error(prompt, answer)
    return None


def should_verify(source: str, decision: Route) -> bool:
    if config.VERIFY_MODE == "off":
        return False
    if source == "remote":
        return False
    if config.VERIFY_MODE == "strict":
        return not (source == "deterministic" and decision.category in {"math", "code_debug", "code_gen"})
    if source == "local" and config.VERIFY_LOCAL:
        return True
    return source == "deterministic" and decision.category in config.VERIFY_CATEGORIES


def remote_fallbacks(decision: Route, roles: dict[str, str]) -> list[Route]:
    """Ordered remote attempts. Only used after a cheaper/free path fails."""
    if decision.category == "logic":
        role_order = ["hard", "default", "minimax"]
    elif decision.category in {"code_debug", "code_gen"}:
        role_order = ["code", "default", "minimax"]
    else:
        role_order = ["default", "hard", "minimax"]

    attempts: list[Route] = [decision]
    seen: set[str] = {decision.model}
    for role in role_order:
        model = roles.get(role)
        if model and model not in seen:
            attempts.append(Route(model=model, max_tokens=decision.max_tokens, category=decision.category))
            seen.add(model)
    return attempts


async def try_local_or_deterministic(task: dict, results: dict, provenance: dict,
                                     roles: dict, budget: Budget) -> bool:
    task_id, prompt = task["task_id"], task["prompt"]
    decision = route(prompt, roles)

    answer = try_deterministic(decision, prompt)
    if answer:
        results[task_id] = answer
        provenance[task_id] = {"source": "deterministic", "route": decision}
        log(f"[{task_id}] {decision.category}: deterministic, 0 tokens")
        return True

    answer = await try_local(decision, prompt, budget)
    if answer:
        results[task_id] = answer
        provenance[task_id] = {"source": "local", "route": decision}
        log(f"[{task_id}] {decision.category}: local, 0 tokens")
        return True

    return False


async def verify_free_answer(task: dict, results: dict, provenance: dict, client,
                             semaphore: asyncio.Semaphore, totals: dict) -> None:
    task_id, prompt = task["task_id"], task["prompt"]
    meta = provenance.get(task_id)
    if not meta:
        return
    decision = meta["route"]
    source = meta["source"]
    if not should_verify(source, decision):
        return
    async with semaphore:
        try:
            checked, usage, changed = await verify_answer(client, decision, prompt, results[task_id])
            add_usage(totals, usage)
            checked = normalize_answer(decision.category, checked, prompt)
            error = validation_error(decision.category, prompt, checked)
            if error:
                log(f"[{task_id}] verify rejected correction: {error[:180]}")
                return
            if changed:
                results[task_id] = checked
                log(f"[{task_id}] {decision.category}: verified/corrected {usage['prompt']}+{usage['completion']}")
            else:
                log(f"[{task_id}] {decision.category}: verified OK {usage['prompt']}+{usage['completion']}")
        except Exception as exc:
            log(f"[{task_id}] verifier failed; keeping {source} answer: {exc}")


async def answer_remote(task: dict, results: dict, client, roles: dict,
                        semaphore: asyncio.Semaphore, totals: dict) -> None:
    task_id, prompt = task["task_id"], task["prompt"]
    decision = route(prompt, roles)

    async with semaphore:
        last_rejected: str | None = None
        for attempt in remote_fallbacks(decision, roles):
            failures = rate_limits = 0
            while failures <= config.MAX_RETRIES and rate_limits <= config.MAX_RATE_LIMIT_RETRIES:
                try:
                    answer, usage = await generate(client, attempt, prompt)
                    add_usage(totals, usage)
                    if not answer:  # reasoning models can return empty content
                        failures += 1
                        log(f"[{task_id}] empty answer from {attempt.model}; trying alternate")
                        break
                    answer = normalize_answer(decision.category, answer, prompt)
                    error = validation_error(decision.category, prompt, answer)
                    if error:
                        last_rejected = answer
                        failures += 1
                        log(f"[{task_id}] {decision.category} validation failed from {attempt.model}: "
                            f"{error[:180]}")
                        break
                    results[task_id] = answer
                    log(f"[{task_id}] {decision.category}: remote {attempt.model} "
                        f"tokens={usage['prompt']}+{usage['completion']}")
                    return
                except RateLimitError:
                    rate_limits += 1
                    await asyncio.sleep(min(2 * rate_limits, 8))
                except Exception as exc:
                    failures += 1
                    log(f"[{task_id}] {attempt.model} attempt {failures} failed: {exc}")
            log(f"[{task_id}] exhausted {attempt.model} after {failures} failures / "
                f"{rate_limits} rate limits")
        if last_rejected:
            results[task_id] = last_rejected
            log(f"[{task_id}] all validated fallbacks failed; keeping last candidate")
            return
        log(f"[{task_id}] giving up after all remote fallbacks")


async def run() -> None:
    start = time.monotonic()
    tasks = load_tasks()
    # Pre-fill fallbacks so every task_id has an answer no matter what happens.
    results = {task["task_id"]: FALLBACK_ANSWER for task in tasks}
    provenance = {}
    totals = {"prompt": 0, "completion": 0, "remote_calls": 0}
    try:
        allowed = config.allowed_models()
        roles = resolve_roles(allowed)
        log(f"Model roles: {roles}")
        log(f"Local model available: {local.available()}")
        client = remote_client()
        budget = Budget(config.MAX_RUNTIME_SECONDS - config.SHUTDOWN_MARGIN_SECONDS - (time.monotonic() - start))
        
        # Pre-load local model synchronously if available
        if local.available():
            log("Pre-loading local model...")
            await asyncio.to_thread(local.generate, "system", "warmup", 1)
            log("Local model loaded.")

        # Phase 1: Local / Deterministic (sequential)
        remaining_tasks = []
        for task in tasks:
            success = await try_local_or_deterministic(task, results, provenance, roles, budget)
            if not success:
                remaining_tasks.append(task)

        if config.VERIFY_MODE != "off" and provenance:
            semaphore = asyncio.Semaphore(config.MAX_CONCURRENCY)
            jobs = [verify_free_answer(task, results, provenance, client, semaphore, totals) for task in tasks]
            await asyncio.wait_for(asyncio.gather(*jobs, return_exceptions=True), timeout=max(budget.left(), 1))
                
        # Phase 2: Remote (concurrent)
        if remaining_tasks:
            semaphore = asyncio.Semaphore(config.MAX_CONCURRENCY)
            jobs = [answer_remote(task, results, client, roles, semaphore, totals) for task in remaining_tasks]
            await asyncio.wait_for(asyncio.gather(*jobs, return_exceptions=True), timeout=max(budget.left(), 1))
    except (TimeoutError, asyncio.TimeoutError):
        log("Deadline reached — flushing partial results.")
    except Exception as exc:
        log(f"Fatal during processing: {exc}")
    finally:
        write_results(results)
        answered = sum(1 for answer in results.values() if answer != FALLBACK_ANSWER)
        print(f"Done: {answered}/{len(results)} answered in {time.monotonic() - start:.1f}s | "
              f"remote calls: {totals['remote_calls']}, "
              f"tokens: {totals['prompt']} in + {totals['completion']} out "
              f"= {totals['prompt'] + totals['completion']} total")


def main() -> None:
    try:
        asyncio.run(run())
    except Exception as exc:
        # Last-resort guard: even a crash before processing must not leave
        # the container without a valid output file.
        print(f"Top-level failure: {exc}", file=sys.stderr)
        try:
            write_results({})
        except Exception:
            pass
    # Hard exit: a llama.cpp generation still running in a worker thread would
    # otherwise block interpreter shutdown past the 10-minute wall (TIMEOUT).
    # The output file is already written and closed at this point.
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)


def _benchmark_local() -> None:
    """python -m src.main --bench-local: measure local model CPU speed."""
    if not local.available():
        print("Local model not available (no file at", config.LOCAL_MODEL_PATH, ")")
        return
    prompt = "Summarise in one sentence: The quick brown fox jumps over the lazy dog near the riverbank at dawn."
    start = time.monotonic()
    text = local.generate("Answer concisely.", prompt, 100)
    elapsed = time.monotonic() - start
    if text is None:
        print("Local generation failed")
        return
    words = len(text.split())
    print(f"Generated ~{words} words in {elapsed:.1f}s (includes model load on first call)")
    start = time.monotonic()
    text = local.generate("Answer concisely.", prompt, 100) or ""
    elapsed = time.monotonic() - start
    print(f"Warm run: ~{len(text.split())} words in {elapsed:.1f}s "
          f"(~{len(text.split()) * 1.3 / max(elapsed, 0.1):.1f} tok/s)")


if __name__ == "__main__":
    if "--bench-local" in sys.argv:
        _benchmark_local()
    else:
        main()
