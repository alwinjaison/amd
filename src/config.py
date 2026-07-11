"""Central configuration. All tunables live here — no magic numbers elsewhere.

Env vars marked HARNESS are injected by the judging harness at evaluation
time (see CLAUDE.md section 5). Never hardcode their values in code or image.
"""
import os


# --- HARNESS contract (read at runtime, never hardcoded) -------------------
def fireworks_api_key() -> str:
    return os.environ["FIREWORKS_API_KEY"]


def fireworks_base_url() -> str:
    return os.environ["FIREWORKS_BASE_URL"]


def allowed_models() -> list[str]:
    return [m.strip() for m in os.environ["ALLOWED_MODELS"].split(",") if m.strip()]


# --- I/O paths (contract: /input/tasks.json -> /output/results.json) -------
# Overridable ONLY so harness/run_local.py can test outside Docker.
INPUT_PATH = os.environ.get("INPUT_PATH", "/input/tasks.json")
OUTPUT_PATH = os.environ.get("OUTPUT_PATH", "/output/results.json")

# --- Runtime budget (hard cap 10 min; reserve margin to flush output) ------
MAX_RUNTIME_SECONDS = int(os.environ.get("MAX_RUNTIME_SECONDS", "600"))
SHUTDOWN_MARGIN_SECONDS = 45

# --- Remote call discipline -------------------------------------------------
MAX_CONCURRENCY = int(os.environ.get("MAX_CONCURRENCY", "8"))
REQUEST_TIMEOUT_SECONDS = int(os.environ.get("REQUEST_TIMEOUT_SECONDS", "60"))
MAX_RETRIES = 1  # bounded — retries eat the runtime budget
MAX_RATE_LIMIT_RETRIES = 4  # 429s are transient; retried with short sleeps

# --- Selective answer verification ----------------------------------------
# off: never spend remote tokens verifying free answers. This is the default
# because only Fireworks tokens are counted, while deterministic/local answers
# are zero-token under the judging proxy.
# selective: audit risky free answers only (local model answers + brittle NER).
# strict: audit every free answer except deterministic math/code with validators.
VERIFY_MODE = os.environ.get("VERIFY_MODE", "off").strip().lower()
VERIFY_CATEGORIES = set(filter(None, os.environ.get(
    "VERIFY_CATEGORIES", "ner").split(",")))
VERIFY_LOCAL = os.environ.get("VERIFY_LOCAL", "1") not in {"0", "false", "False"}
VERIFY_MAX_TOKENS_BY_CATEGORY = {
    "factual": 90,
    "math": 50,
    "sentiment": 35,
    "summarisation": 90,
    "ner": 140,
    "code_debug": 260,
    "logic": 120,
    "code_gen": 260,
    "unknown": 120,
}

# --- Remote model roles (CLAUDE.md section 5 table) -------------------------
# Matched as substrings against ALLOWED_MODELS at runtime, first hit wins.
# Primary patterns are the published eval models; the later patterns only
# exist in the dev stand-in list (Gemma 4 is not serverless on the public
# Fireworks API, so dev calibration uses substitutes — see harness/run_local.py).
MODEL_ROLE_PATTERNS = {
    "default": ["26b-a4b", "glm"],           # eval: gemma-4-26b-a4b-it | dev: glm-5p2
    "code": ["kimi", "code"],                # kimi-k2p7-code (works in dev AND eval)
    "hard": ["31b-it", "gpt-oss"],           # eval: gemma-4-31b-it | dev: gpt-oss-120b
    "minimax": ["minimax"],                  # last-resort fallback
}

ROLE_OVERRIDE_ENV = {
    "default": ("MODEL_DEFAULT", "MODEL_CHEAP"),
    "code": ("MODEL_CODE",),
    "hard": ("MODEL_HARD", "MODEL_STRONG"),
    "minimax": ("MODEL_MINIMAX", "MODEL_FALLBACK"),
}

# Which role each task category escalates to when it goes remote.
ROLE_BY_CATEGORY = {
    "code_debug": "code",
    "code_gen": "code",
    "logic": "hard",
    # everything else -> "default"
}

# --- Local model (zero-token path, baked into the image) --------------------
LOCAL_MODEL_PATH = os.environ.get("LOCAL_MODEL_PATH", "/models/local.gguf")
LOCAL_CONTEXT_SIZE = 4096
LOCAL_MAX_SECONDS = 30  # per-task local generation budget before falling through
# Grading env is 2 vCPU (official, 2026-07-08). More threads than cores = thrashing.
# os.cpu_count() sees the HOST's cores inside a cgroup-limited container, so this
# must be explicit, not auto-detected. Override for dev benchmarking only.
LOCAL_THREADS = int(os.environ.get("LOCAL_THREADS", "2"))

# Adaptive degrade (CLAUDE.md section 4): the local path is slow and sequential;
# when the remaining budget can't absorb another local generation plus slack for
# a remote fallback, skip local and go remote (fast, parallel) instead.
LOCAL_SECONDS_ESTIMATE = 15.0   # initial per-task guess incl. load amortization; refined at runtime
LOCAL_TIME_RESERVE_SECONDS = 30  # slack kept for remote fallback + final flush

# Categories the local model answers outright (zero tokens). V3 defaults to
# remote-first because the previous hybrid submission failed the accuracy gate
# from optimistic local answers. Env-overridable (comma-separated) for later
# calibration runs after deterministic validators are added.
LOCAL_CATEGORIES = set(filter(None, os.environ.get(
    "LOCAL_CATEGORIES", "factual,sentiment").split(",")))
# Categories where a local attempt is kept only if it passes verification.
LOCAL_VERIFIED_CATEGORIES = set(filter(None, os.environ.get(
    "LOCAL_VERIFIED_CATEGORIES", "code_debug,code_gen").split(",")))

# --- Per-category output caps (every remote output token is scored) --------
MAX_TOKENS_BY_CATEGORY = {
    "factual": 300,
    "math": 300,
    "sentiment": 100,
    "summarisation": 150,
    "ner": 250,
    "code_debug": 600,
    "logic": 300,
    "code_gen": 600,
    "unknown": 300,
}
