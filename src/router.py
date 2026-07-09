"""Task categorisation and routing. Classification runs locally — it is free.

Remote model selection is role-based (config.MODEL_ROLE_PATTERNS) and matched
defensively against whatever ALLOWED_MODELS contains at runtime — substring
hits with safe fallbacks, never a lookup that can raise (CLAUDE.md section 5).
"""
import re
import os
from dataclasses import dataclass

from . import config

# First match wins. Heuristics over the 8 categories in docs/instructions.md —
# refine these against harness/eval_tasks.json and real task phrasing.
_CATEGORY_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("code_debug", re.compile(
        r"\b(bug|debug|fix (the|this|its)?\s*(code|bug)?|error in the code|doesn'?t behave|"
        r"does not behave|docstring promises|make it honest|snippet doesn'?t|first summari[sz]e .* then fix)\b",
        re.I)),
    ("code_gen", re.compile(
        r"\b(write|implement|create) (a |an )?(python )?(function|class|program|script|utility)\b|"
        r"\b(python utility|utility called|function (called|named)|called\s+[a-zA-Z_]\w*)\b",
        re.I)),
    ("sentiment", re.compile(
        r"\bsentiment\b|\bclassify\b.*\b(positive|negative|neutral|mixed)\b|"
        r"\b(happy|unhappy|indifferent)\b|\bflag this feedback\b|\bcustomer wrote\b",
        re.I)),
    ("summarisation", re.compile(
        r"\b(summari[sz]e|condense|tl;?dr|boil .* down|compress|headline|single crisp line)\b",
        re.I)),
    ("ner", re.compile(
        r"\bnamed entit|\bentit(y|ies)\b|extract .*(person|organi[sz]ation|location|date)|"
        r"\blist every (person|company|place|calendar reference)|\bperson, company, place\b|"
        r"\bpeople, compan(y|ies), places?\b",
        re.I)),
    ("logic", re.compile(
        r"\b(puzzle|deduce|constraints?|who (is|owns|sits|lives)|who chose|who brought|"
        r"each (chose|brought|failed)|different (color|minute|fruit)|valid order|must run in order|"
        r"which service|failed before|seat(ed|ing)?|sits?|in a row|the order|"
        r"comes (before|after)|is (before|after)|immediately (after|before)|heavier than|"
        r"lighter than|heaviest|twice as old|three times as old|how old (are|is)|"
        r"lockers?|runners?|finished a race|cars? .* line|knights?|knaves?|square table|"
        r"left hand|right hand|scheduled?|must be scheduled|all conditions)\b",
        re.I)),
    ("math", re.compile(r"\b(calculate|how (much|many)|percent(age)?|discount|tax|price|cost|average|perimeter|area|sum of|grows?|speed|km/h|mph|weighted score|plus)\b|\d+\s*[-+*/%]\s*\d+|\d+%", re.I)),
    ("factual", re.compile(
        r"\b(what (is|are|causes)|why|explain|define|describe|difference between|"
        r"purpose of|how (does|do|did)|name the|what year|when did)\b",
        re.I)),
]


@dataclass
class Route:
    model: str
    max_tokens: int
    category: str


def classify(prompt: str) -> str:
    for category, pattern in _CATEGORY_PATTERNS:
        if pattern.search(prompt):
            return category
    return "unknown"


def resolve_roles(allowed: list[str]) -> dict[str, str]:
    """Map each role to a concrete model from ALLOWED_MODELS. Never raises:
    unmatched roles fall back to any Gemma (terse, bonus-eligible), then to
    the first allowed model."""
    fallback = next((m for m in allowed if "gemma" in m.lower()), allowed[0])

    def override(role: str) -> str | None:
        candidates = ("MODEL",) + config.ROLE_OVERRIDE_ENV.get(role, ())
        for env_name in candidates:
            requested = os.environ.get(env_name)
            if requested and requested in allowed:
                return requested
        return None

    def find(patterns: list[str]) -> str:
        for pattern in patterns:
            for model in allowed:
                if pattern in model.lower():
                    return model
        return fallback

    return {
        role: override(role) or find(patterns)
        for role, patterns in config.MODEL_ROLE_PATTERNS.items()
    }


def route(prompt: str, roles: dict[str, str]) -> Route:
    category = classify(prompt)
    role = config.ROLE_BY_CATEGORY.get(category, "default")
    if category == "factual" and re.search(r"\b(origin|history|populari[sz]ed|why do .* call|term)\b", prompt, re.I):
        role = "hard"
    return Route(
        model=roles[role],
        max_tokens=config.MAX_TOKENS_BY_CATEGORY.get(category, config.MAX_TOKENS_BY_CATEGORY["unknown"]),
        category=category,
    )
