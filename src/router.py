"""Task categorisation and routing. Classification runs locally — it is free.

Remote model selection is role-based (config.MODEL_ROLE_PATTERNS) and matched
defensively against whatever ALLOWED_MODELS contains at runtime — substring
hits with safe fallbacks, never a lookup that can raise (CLAUDE.md section 5).
"""
import re
import os
from dataclasses import dataclass

from . import config

_KEYWORDS = {
    "code_debug": [
        r"\b(fix|debug|find the bug|what'?s wrong|why (does|is)n'?t|error in)\b.*\bcode\b",
        r"\bbug\b", r"\bdebug\b", r"\bfix (this|the|my) (code|function|snippet|program)\b",
        r"\bwhy (does|is)n'?t (this|it|my)\b", r"\bcorrect(ed)? (version|implementation)\b",
        r"\btraceback\b", r"\bstack ?trace\b", r"\bthrows? an? (error|exception)\b",
        r"\bwhat (did i do wrong|went wrong)\b", r"\b(runs?|loops?) forever\b",
        r"\binfinite loop\b", r"\breturns? \w+ instead\b", r"\btell me why\b",
    ],
    "code_gen": [
        r"\b(write|create|produce|build|give me|need|implement) (a|an|me a)?\s?(\w+\s)?(function|program|script|method|class|routine)\b",
        r"\bimplement (a |an |the )?\w+", r"\bgenerate (code|a function)\b", r"\bcode that\b",
        r"\bfunction (that|to)\b", r"\bscript (that|to)\b", r"\bmethod (that|to)\b",
    ],
    "sentiment": [
        r"\bsentiment\b", r"\bpositive or negative\b", r"\bpositive, negative\b",
        r"\bclassify the (tone|emotion|sentiment)\b", r"\bis this (review|tweet|comment)\b",
        r"\b(positive|negative|neutral)\s+sentiment\b",
        r"\bemotional tone\b", r"\btone of (this|the|that)\b", r"\bhow (positive|negative)\b",
        r"\b(mood|emotion|attitude) of (this|the|that)\b", r"\b(happy|upset|angry|sad) or\b",
        r"\brate the (mood|tone|sentiment)\b",
    ],
    "summarisation": [
        r"\bsummari[sz]e\b", r"\bsummary\b", r"\btl;?dr\b", r"\bcondense\b",
        r"\bin (one|a single|two|three) sentences?\b", r"\bin \d+ words?\b",
        r"\bshorten\b", r"\bkey points\b", r"\bthe gist\b", r"\bboil .* down\b",
        r"\bmain (idea|point|takeaway)", r"\bin a (single|one) line\b",
    ],
    "ner": [
        r"\bnamed entit", r"\bextract (all )?(the )?(entit|name|person|organi|location|date)",
        r"\blist (all )?(the )?(people|organi[sz]ations?|locations?|dates?)\b",
        r"\bidentify (the )?(person|org|location|date|entit)",
        r"\b(person|org|organization|location|date)\s*[:=]",
        r"\b(mentioned|named) in (this|the|below)", r"\bpull out (every|all|the)\b",
        r"\b(company|people|place|person) names?\b", r"\bwho and what\b",
    ],
    "logic": [
        r"\bpuzzle\b", r"\bwho (owns|sits|lives|drinks|chose|brought)\b",
        r"\bif and only if\b", r"\bexactly one\b", r"\bat least one\b",
        r"\beach (person|house|box|day)\b.*\b(exactly|only|one)\b",
        r"\bconstraints?\b", r"\bdeduce\b", r"\blogically\b",
        r"\bthe following (clues|facts|statements)\b",
        r"\beach (have|has|own|owns|is|are)? ?a different\b",
        r"\bif all \w+ are\b", r"\b(definitely|necessarily) (true|follows?|a)\b",
        r"\b(seating|scheduled|sequence|order from left to right|what is the order)\b",
        r"\b(left|right) of\b", r"\bimmediately to the (left|right)\b",
        r"\bhow old is each\b", r"\ball conditions must be satisfied\b",
    ],
    "math": [
        r"\bcalculate\b", r"\bcompute\b", r"\bhow (much|many)\b", r"\bpercent",
        r"\b\d+\s*%", r"\bsum of\b", r"\baverage\b", r"\bprojection\b",
        r"\bwhat is \d", r"\b\d+\s*[+\-*/x×÷]\s*\d+", r"\bsolve for\b",
        r"\btotal (cost|price|amount)\b", r"\bround(ed)?\b", r"\bdecimal (place|point)",
        r"\bratio\b", r"\b\d+\s*:\s*\d+", r"\b(interest|discount)\b",
        r"\bfind the (largest|smallest|value|angle|area|sum|total)\b",
        r"\b(perimeter|rectangle|area)\b",
    ],
    "factual": [
        r"\bwhat is\b", r"\bwhat are\b", r"\bwho (was|were)\b", r"\bwhen (did|was)\b",
        r"\bwhere (is|was)\b", r"\bwhy (is|do|does)\b", r"\bhow (do|does)\b",
        r"\bexplain\b", r"\bdefine\b", r"\bdescribe\b", r"\bwhat does .* mean\b",
        r"\btell me about\b", r"\bgive an overview\b", r"\bdifference(s)? between\b",
    ],
}

_PRIORITY = [
    "code_debug",
    "code_gen",
    "sentiment",
    "ner",
    "summarisation",
    "logic",
    "math",
    "factual",
]

_CATEGORY_PATTERNS: list[tuple[str, re.Pattern]] = [
    (cat, re.compile("|".join(_KEYWORDS[cat]), re.I))
    for cat in _PRIORITY
]


@dataclass
class Route:
    model: str
    max_tokens: int
    category: str


def classify(prompt: str) -> str:
    if re.search(r"\bwhy do .* call .*['\"]?bugs?['\"]?.*answer in .*sentences?\b", prompt, re.I):
        return "factual"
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
