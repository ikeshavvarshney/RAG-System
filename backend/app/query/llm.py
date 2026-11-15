import asyncio
import json
import logging
import re
from typing import Any

from app.core.config import settings
from app.core.gemini_client import GeminiClient, minimal_thinking_config
from app.query import qwen

logger = logging.getLogger(__name__)

_client = GeminiClient()

_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)
_JSON_SPAN = re.compile(r"\{.*\}|\[.*\]", re.DOTALL)


def warm_up() -> None:
    _client.warm_up_generation()


async def generate(
    stage: str, prompt: str, max_output_tokens: int, model: str | None = None, local_input: str | None = None
) -> str:
    """Gemini, or the fine-tuned Qwen model for stages listed in QWEN_STAGES, falling back to Gemini on any error."""
    if local_input is not None and qwen.enabled(stage):
        try:
            return await qwen.generate(stage, local_input)
        except Exception as exc:  # noqa: BLE001 - server stopped or failing: Gemini answers instead
            logger.warning("%s: local model failed (%s: %s); using Gemini", stage, type(exc).__name__, exc)
    return await asyncio.to_thread(
        _client.generate,
        stage,
        model or settings.QUERY_MODEL,
        prompt,
        minimal_thinking_config(max_output_tokens),
    )


async def generate_json(
    stage: str, prompt: str, max_output_tokens: int, model: str | None = None, local_input: str | None = None
) -> Any | None:
    try:
        text = await generate(stage, prompt, max_output_tokens, model, local_input)
    except Exception:  # noqa: BLE001 - callers decide the fallback
        logger.warning("%s: LLM call failed", stage, exc_info=True)
        return None
    parsed = parse_json(text)
    if parsed is None:
        logger.warning("%s: unparseable LLM output: %.200r", stage, text)
    return parsed


def parse_json(text: str | None) -> Any | None:
    if not text:
        return None
    cleaned = _FENCE.sub("", text.strip())
    for candidate in (cleaned, *_JSON_SPAN.findall(cleaned)):
        try:
            return json.loads(candidate)
        except ValueError:
            continue
    return None
