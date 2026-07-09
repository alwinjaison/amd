"""Zero-token router regression check.

Run from the repo root:
    python scripts/check_router.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.router import classify  # noqa: E402


CASES: list[tuple[str, str]] = [
    ("What is the difference between RAM and ROM?", "factual"),
    ("Why do software teams call defects 'bugs'? Answer in two sentences.", "factual"),
    ("Calculate 15% of 240 plus 20% of 150.", "math"),
    ("A shirt costs $80, has a 25% discount, then 8% tax. What is final price?", "math"),
    ("Classify the sentiment as positive, negative, or neutral: 'Great, it broke again.'", "sentiment"),
    ("Summarise in exactly seven words: Bees are declining because of pesticides.", "summarisation"),
    ("Extract and label all named entities in: 'Tim Cook visited Paris in 2024.'", "ner"),
    ("Fix the bug in this code:\ndef add_all(nums):\n    total = 1\n    return total", "code_debug"),
    ("Four cars are parked in a line. The van is left of the truck. What order?", "logic"),
    ("Write a Python function median(nums) that returns the median.", "code_gen"),
]


def main() -> int:
    failures = []
    for prompt, expected in CASES:
        got = classify(prompt)
        if got != expected:
            failures.append((prompt, expected, got))

    if failures:
        print(f"{len(failures)} router regression(s):")
        for prompt, expected, got in failures:
            snippet = prompt.replace("\n", " ")[:90]
            print(f"  expected {expected:14s} got {got:14s} | {snippet}")
        return 1

    print(f"Router check passed: {len(CASES)}/{len(CASES)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
