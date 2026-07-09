"""Grade output/results.json against a task file with an LLM judge.

This mimics the hackathon's accuracy gate (dev-side approximation) and prints
per-category accuracy. Any task file can be used if entries include:
task_id, prompt, expected, and optionally category.

Usage:
    python harness/evaluate.py
    python harness/evaluate.py harness/stress_01_easy.json
    python harness/evaluate.py harness/stress_01_easy.json output/results.json
"""
import json
import os
import sys
import time
from pathlib import Path

from openai import OpenAI, RateLimitError

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from harness.run_local import DEV_BASE_URL, DEV_MODELS, load_dotenv  # noqa: E402

JUDGE_PROMPT = """Task given to an AI agent:
{prompt}

Expected answer (key points):
{expected}

Agent's answer:
{answer}

Does the agent's answer correctly satisfy the task's intent per the expected key points?
Reply with exactly one word: CORRECT or INCORRECT."""


def _resolve(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def main() -> None:
    load_dotenv(ROOT / ".env")
    if "FIREWORKS_API_KEY" not in os.environ:
        sys.exit("Set FIREWORKS_API_KEY in your environment or repo-root .env")

    task_path = _resolve(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("harness/eval_tasks.json"))
    result_path = _resolve(Path(sys.argv[2]) if len(sys.argv) > 2 else Path("output/results.json"))

    tasks = {t["task_id"]: t for t in json.loads(task_path.read_text(encoding="utf-8"))}
    results = {r["task_id"]: r["answer"] for r in json.loads(result_path.read_text(encoding="utf-8"))}

    judge_model = DEV_MODELS.split(",")[0]
    client = OpenAI(
        base_url=os.environ.get("FIREWORKS_BASE_URL", DEV_BASE_URL),
        api_key=os.environ["FIREWORKS_API_KEY"],
    )

    by_category: dict[str, list[bool]] = {}
    for task_id, task in tasks.items():
        if "expected" not in task:
            continue
        if task_id not in results:
            continue
        answer = results[task_id]
        for _ in range(8):
            try:
                verdict = client.chat.completions.create(
                    model=judge_model,
                    messages=[{"role": "user", "content": JUDGE_PROMPT.format(
                        prompt=task["prompt"], expected=task["expected"], answer=answer)}],
                    max_tokens=5,
                    temperature=0,
                    extra_body={"reasoning_effort": "none"},
                ).choices[0].message.content.strip().upper()
                break
            except RateLimitError:
                time.sleep(5)
        else:
            verdict = "SKIPPED"
        ok = verdict.startswith("CORRECT")
        category = task.get("category", "unknown")
        by_category.setdefault(category, []).append(ok)
        if not ok:
            print(f"  WRONG {task_id}: {answer[:160]!r}")

    total = correct = 0
    print("\n=== Accuracy by category ===")
    for category, verdicts in sorted(by_category.items()):
        total += len(verdicts)
        correct += sum(verdicts)
        print(f"  {category:15s} {sum(verdicts)}/{len(verdicts)}")
    print(f"  {'OVERALL':15s} {correct}/{total} ({correct / max(total, 1):.0%})")


if __name__ == "__main__":
    main()
