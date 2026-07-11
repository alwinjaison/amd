"""Answer generation. Terse prompts, capped output — every remote token is scored.

Reasoning suppression (CLAUDE.md section 2): reasoning models (glm-5p2 in dev,
Gemma 4 thinking mode at eval) burn the output budget on visible thinking and
get truncated before answering. Fireworks accepts `reasoning_effort: "none"`
for these; models that reject the param get a plain retry and are remembered.
"""
import re

from openai import AsyncOpenAI, BadRequestError

from . import config
from .router import Route

_UNIVERSAL = "Follow formatting and count constraints exactly. Treat quotes as source."
_NO_THINKING = " Do not show reasoning. Output answer only."

# One short system line per category beats a long generic preamble.
_SYSTEM_BY_CATEGORY = {
    "factual": "Answer concisely. Define acronyms/properties. For how/why, list validation steps. For history, include origin and popularization. Short bullets only, no filler.",
    "math": "Solve carefully. Output final answer and brief calculation.",
    "sentiment": "Classify as positive, negative, neutral, or mixed (or exact label requested). Distinguish mild ambivalence from unhappiness. Note sarcasm. One-line justification.",
    "summarisation": "Output requested summary matching length/format constraints exactly. No metadata. Cover main themes first.",
    "ner": "Extract entities with labels: Person, Organization, Location, Date. Keep dates separate. Label events as Organization, venues as Location. Use shortest exact span.",
    "code_debug": "State bug in one sentence, then provide one corrected Python implementation without markdown fences.",
    "logic": "Solve constraints and output final answer clearly.",
    "code_gen": "Return one plain Python implementation with requested signature. Handle edge cases. No markdown fences.",
    "unknown": "Answer matching constraints. No markdown fences for code. Extract using clear labels.",
}

_THINK_TAGS = re.compile(r"<think>.*?</think>\s*", re.DOTALL)

# Per-model: does it accept the reasoning_effort param? Learned at runtime.
_reasoning_param_ok: dict[str, bool] = {}


def system_for(category: str, local: bool = False) -> str:
    """The no-thinking suffix suppresses reasoning-model output; on local
    non-reasoning models it backfires (suppresses asked-for justification)."""
    base = _SYSTEM_BY_CATEGORY.get(category, _SYSTEM_BY_CATEGORY["unknown"])
    base = _UNIVERSAL + base
    return base if local else base + _NO_THINKING


def _unpack(response) -> tuple[str, dict]:
    text = _THINK_TAGS.sub("", response.choices[0].message.content or "").strip()
    usage = {"prompt": 0, "completion": 0}
    if response.usage:
        usage = {"prompt": response.usage.prompt_tokens or 0,
                 "completion": response.usage.completion_tokens or 0}
    return text, usage


async def generate(client: AsyncOpenAI, route: Route, prompt: str) -> tuple[str, dict]:
    """Returns (answer_text, usage) where usage = {"prompt": n, "completion": n}."""
    kwargs = dict(
        model=route.model,
        messages=[
            {"role": "system", "content": system_for(route.category)},
            {"role": "user", "content": prompt},
        ],
        max_tokens=route.max_tokens,
        temperature=0,
    )
    if _reasoning_param_ok.get(route.model, True):
        try:
            response = await client.chat.completions.create(
                **kwargs, extra_body={"reasoning_effort": "none"})
            _reasoning_param_ok[route.model] = True
            return _unpack(response)
        except BadRequestError:
            _reasoning_param_ok[route.model] = False
    return _unpack(await client.chat.completions.create(**kwargs))


def _verification_prompt(category: str, prompt: str, answer: str) -> str:
    if category == "math":
        return f"Task: {prompt}\nAnswer: {answer}\nCorrect? Reply OK or corrected final answer only."
    if category == "ner":
        return (
            "Check entity labels only. Required labels: Person, Organization, Location, Date.\n"
            f"Task: {prompt}\nAnswer:\n{answer}\nReply OK or corrected labels only."
        )
    if category in {"code_debug", "code_gen"}:
        return f"Task: {prompt}\nAnswer:\n{answer}\nReply OK or corrected Python answer only."
    if category == "summarisation":
        return f"Task: {prompt}\nAnswer: {answer}\nReply OK or corrected summary only."
    return f"Task: {prompt}\nAnswer: {answer}\nReply OK if correct; otherwise corrected answer only."


async def verify_answer(client: AsyncOpenAI, route: Route, prompt: str,
                        answer: str) -> tuple[str, dict, bool]:
    """Risk-gated remote audit. Returns (possibly_corrected_answer, usage, changed)."""
    kwargs = dict(
        model=route.model,
        messages=[
            {"role": "system", "content": "Verifier. No reasoning. Reply exactly OK or corrected answer only."},
            {"role": "user", "content": _verification_prompt(route.category, prompt, answer)},
        ],
        max_tokens=config.VERIFY_MAX_TOKENS_BY_CATEGORY.get(
            route.category, config.VERIFY_MAX_TOKENS_BY_CATEGORY["unknown"]),
        temperature=0,
    )
    if _reasoning_param_ok.get(route.model, True):
        try:
            response = await client.chat.completions.create(
                **kwargs, extra_body={"reasoning_effort": "none"})
            _reasoning_param_ok[route.model] = True
            text, usage = _unpack(response)
        except BadRequestError:
            _reasoning_param_ok[route.model] = False
            text, usage = _unpack(await client.chat.completions.create(**kwargs))
    else:
        text, usage = _unpack(await client.chat.completions.create(**kwargs))

    normalized = text.strip()
    if not normalized or normalized.upper().startswith("OK"):
        return answer, usage, False
    return normalized, usage, True
