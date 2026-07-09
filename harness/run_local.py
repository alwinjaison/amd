"""Local mock harness — simulates the judging environment outside Docker.

Usage (from repo root, with `pip install -r requirements.txt` done):
    python harness/run_local.py                    # uses harness/sample_tasks.json
    python harness/run_local.py path/to/tasks.json

Reads FIREWORKS_API_KEY from your environment or a repo-root .env file.
The .env is for LOCAL DEV ONLY — it is gitignored and dockerignored and must
never end up in the image or the repo (CLAUDE.md sections 4 and 9).
"""
import os
import runpy
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Dev-only defaults. At evaluation time the harness injects the real values;
# the container code itself never falls back to these.
# The Gemma 4 eval models are NOT serverless on the public Fireworks API
# (verified 2026-07-07: 404 with a personal key; on-demand deployment only —
# the judging proxy fronts organizer-funded deployments). Dev calibration
# therefore uses serverless stand-ins for the Gemma roles; kimi-k2p7-code and
# minimax-m3 are the real eval models and work directly.
DEV_BASE_URL = "https://api.fireworks.ai/inference/v1"
DEV_MODELS = ",".join(
    f"accounts/fireworks/models/{m}" for m in (
        "glm-5p2",         # stand-in for gemma-4-26b-a4b-it (default role)
        "kimi-k2p7-code",  # real eval model (code role)
        "gpt-oss-120b",    # stand-in for gemma-4-31b-it (hard role)
        "minimax-m3",      # real eval model (last resort)
    )
)


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip())


def main() -> None:
    load_dotenv(ROOT / ".env")
    os.environ.setdefault("FIREWORKS_BASE_URL", DEV_BASE_URL)
    os.environ.setdefault("ALLOWED_MODELS", DEV_MODELS)
    # Personal keys have low rate limits; the eval proxy sets its own value.
    os.environ.setdefault("MAX_CONCURRENCY", "3")
    if "FIREWORKS_API_KEY" not in os.environ:
        sys.exit("Set FIREWORKS_API_KEY in your environment or in a repo-root .env file.")

    tasks = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "harness" / "sample_tasks.json"
    input_dir, output_dir = ROOT / "input", ROOT / "output"
    input_dir.mkdir(exist_ok=True)
    output_dir.mkdir(exist_ok=True)
    shutil.copy(tasks, input_dir / "tasks.json")

    os.environ["INPUT_PATH"] = str(input_dir / "tasks.json")
    os.environ["OUTPUT_PATH"] = str(output_dir / "results.json")

    sys.path.insert(0, str(ROOT))
    try:
        runpy.run_module("src.main", run_name="__main__")
    except SystemExit:
        pass
    print(f"\nResults written to {output_dir / 'results.json'}")


if __name__ == "__main__":
    main()
