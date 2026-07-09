"""Run the baked local model directly over a task file.

This bypasses Fireworks entirely so we can measure local-model capability by
category. Run inside the Docker image, because host Python may not have
llama-cpp-python installed:

docker run --rm --cpus=2 --memory=4g \
  -v "$PWD/harness:/harness" -v "$PWD/output:/output" \
  --entrypoint python token-optimization:latest \
  /harness/probe_local.py /harness/deep_local_capability.json /output/local_probe.json
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, "/app")

from src import config, local, solvers
from src.answer import system_for
from src.router import classify


def main() -> None:
    task_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/output/local_probe.json")
    tasks = json.loads(task_path.read_text(encoding="utf-8"))
    results = []
    output_path.parent.mkdir(parents=True, exist_ok=True)
    started_all = time.monotonic()
    for task in tasks:
        prompt = task["prompt"]
        category = task.get("category") or classify(prompt)
        max_tokens = config.MAX_TOKENS_BY_CATEGORY.get(category, config.MAX_TOKENS_BY_CATEGORY["unknown"])
        started = time.monotonic()
        answer = local.generate(system_for(category, local=True), prompt, max_tokens)
        elapsed = time.monotonic() - started
        result = {
            "task_id": task["task_id"],
            "answer": answer or "Unable to answer.",
            "category": category,
            "elapsed": round(elapsed, 2),
        }
        if category in {"code_debug", "code_gen"}:
            code_checker = getattr(solvers, "code_runs", getattr(solvers, "code_compiles", None))
            result["code_runs"] = bool(answer and code_checker and code_checker(answer))
        print(f"{task['task_id']} {category} {elapsed:.1f}s", file=sys.stderr)
        results.append(result)
        output_path.write_text(json.dumps(results, ensure_ascii=False), encoding="utf-8")
    print(f"Done local probe: {len(results)} tasks in {time.monotonic() - started_all:.1f}s")


if __name__ == "__main__":
    main()
