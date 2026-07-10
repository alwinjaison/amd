"""In-process local model — the zero-token path (CLAUDE.md section 3).

Loads lazily from LOCAL_MODEL_PATH. If the file or llama-cpp-python is
missing, the local path reports unavailable and callers fall through to
remote. llama.cpp is not safe for concurrent generation, so calls are
serialized with a lock; run them via asyncio.to_thread.
"""
import os
import threading

from . import config

_llm = None
_lock = threading.Lock()
_broken = False


def available() -> bool:
    return not _broken and os.path.exists(config.LOCAL_MODEL_PATH)


def generate(system: str, prompt: str, max_tokens: int,
             should_proceed=None) -> str | None:
    """Returns the answer text, or None if the local path can't produce one.

    should_proceed: optional callable re-checked AFTER acquiring the lock —
    tasks can queue behind a slow generation for a long time, and the time
    budget that justified going local may be gone by their turn.
    """
    global _llm, _broken
    if not available():
        return None
    with _lock:
        if should_proceed and not should_proceed():
            return None
        try:
            if _llm is None:
                from llama_cpp import Llama
                _llm = Llama(
                    model_path=config.LOCAL_MODEL_PATH,
                    n_ctx=config.LOCAL_CONTEXT_SIZE,
                    n_threads=config.LOCAL_THREADS,
                    verbose=False,
                )
            out = _llm.create_chat_completion(
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                max_tokens=max_tokens,
                temperature=0,
            )
            text = (out["choices"][0]["message"]["content"] or "").strip()
            return text or None
        except Exception as exc:
            # One hard failure (bad file, OOM, missing lib) disables the local
            # path for the rest of the run rather than failing every task.
            _broken = True
            import sys
            print(f"Local model disabled: {exc}", file=sys.stderr)
            return None
