"""Client for the fine-tuned Qwen3-1.7B query model on a llama.cpp server (finetune/, backend/scripts/llm_server.py).

The model was trained on short tagged inputs, not the Gemini prompts, so each stage passes its fields through
``tagged`` and the reply already has the shape the stage parses.
"""

import httpx

from app.core.config import settings

STAGE_TASKS = {
    "query_greeting": "greeting",
    "query_guardrail": "guardrail",
    "query_history": "history",
    "query_expansion": "expansion",
    "query_decomposition": "decomposition",
    "query_web_rewrite": "web_rewrite",
}
MAX_TOKENS = {"greeting": 16, "guardrail": 60, "history": 80, "web_rewrite": 60, "expansion": 160, "decomposition": 200}


def tagged(stage: str, **fields: object) -> str:
    parts = [f"<task>{STAGE_TASKS[stage]}</task>"]
    parts += [f"<{name}>{value}</{name}>" for name, value in fields.items() if value not in (None, "")]
    return "\n".join(parts)


def enabled(stage: str) -> bool:
    return bool(settings.QWEN_BASE_URL) and stage in settings.qwen_stages()


async def generate(stage: str, local_input: str) -> str:
    async with httpx.AsyncClient(timeout=settings.QWEN_TIMEOUT_SEC) as client:
        response = await client.post(
            f"{settings.QWEN_BASE_URL.rstrip('/')}/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.QWEN_API_KEY}"},
            json={
                "messages": [{"role": "user", "content": local_input}],
                "temperature": 0,
                "max_tokens": MAX_TOKENS[STAGE_TASKS[stage]],
                "chat_template_kwargs": {"enable_thinking": False},
            },
        )
        response.raise_for_status()
    text = response.json()["choices"][0]["message"]["content"] or ""
    return text.replace("<think>", "").replace("</think>", "").strip()
