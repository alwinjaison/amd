"""OpenAI-compatible async client for Fireworks through the judging proxy."""
from openai import AsyncOpenAI

from . import config


def remote_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=config.fireworks_api_key(),
        base_url=config.fireworks_base_url(),
        timeout=config.REQUEST_TIMEOUT_SECONDS,
        max_retries=0,  # retries are handled by the caller within the runtime budget
    )
