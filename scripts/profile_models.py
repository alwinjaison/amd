"""Profile allowed Fireworks models for latency and token behavior.

Run from the repo root after setting FIREWORKS_API_KEY, FIREWORKS_BASE_URL,
and ALLOWED_MODELS, or after creating .env:
    python scripts/profile_models.py
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

from openai import BadRequestError, OpenAI

ROOT = Path(__file__).resolve().parent.parent


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def allowed_models() -> list[str]:
    raw = os.environ.get("ALLOWED_MODELS", "")
    return [model.strip() for model in raw.split(",") if model.strip()]


def profile(client: OpenAI, model: str) -> dict[str, str | int | float | bool]:
    messages = [
        {"role": "system", "content": "Answer concisely. Output only the answer."},
        {"role": "user", "content": "What is 15% of 240?"},
    ]
    started = time.monotonic()
    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            max_tokens=40,
            temperature=0,
            extra_body={"reasoning_effort": "none"},
        )
    except BadRequestError:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            max_tokens=40,
            temperature=0,
        )
    elapsed = time.monotonic() - started
    content = (response.choices[0].message.content or "").strip()
    usage = response.usage
    return {
        "model": model,
        "latency_s": round(elapsed, 2),
        "prompt": usage.prompt_tokens if usage else 0,
        "completion": usage.completion_tokens if usage else 0,
        "blank": not bool(content),
        "answer": content[:80],
    }


def main() -> int:
    load_dotenv(ROOT / ".env")
    missing = [name for name in ("FIREWORKS_API_KEY", "FIREWORKS_BASE_URL", "ALLOWED_MODELS")
               if not os.environ.get(name)]
    if missing:
        print(f"Missing env vars: {', '.join(missing)}", file=sys.stderr)
        return 1

    models = allowed_models()
    client = OpenAI(
        api_key=os.environ["FIREWORKS_API_KEY"],
        base_url=os.environ["FIREWORKS_BASE_URL"],
        timeout=30,
        max_retries=0,
    )
    print("model\tlatency_s\tprompt\tcompletion\tblank\tanswer")
    for model in models:
        try:
            row = profile(client, model)
            print(
                f"{row['model']}\t{row['latency_s']}\t{row['prompt']}\t"
                f"{row['completion']}\t{row['blank']}\t{row['answer']}"
            )
        except Exception as exc:
            print(f"{model}\tERROR\t{type(exc).__name__}: {str(exc)[:120]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
