from collections.abc import AsyncGenerator, Mapping
from decimal import Decimal

import anthropic

from backend.config import settings

client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

# Prices per token (input/output) in USD. Verify when updating models.
# Verificados con la skill claude-api el 2026-11-03 (fase 1, H0).
_COST_PER_TOKEN: dict[str, dict[str, float]] = {
    "claude-haiku-4-5-20251001": {"in": 1e-6, "out": 5e-6},
    "claude-sonnet-4-6": {"in": 3e-6, "out": 15e-6},
    "claude-opus-4-8": {"in": 5e-6, "out": 25e-6},
}

# Modelos que rechazan temperature con 400. D23: Sonnet 4.6 sí la acepta (fase 1, H3.0:
# HTTP 200 con temperature=0.2), así que solo queda Opus 4.8.
_MODELS_NO_TEMPERATURE = {"claude-opus-4-8"}


def compute_cost(model: str, usage: Mapping[str, int]) -> Decimal:
    """
    Coste en USD de una llamada a partir de su uso (claves de la API de Anthropic).

    Caché: escritura ×1,25 y lectura ×0,1 del precio de entrada. Modelo desconocido → 0.
    Lo comparten turnos, compresor y síntesis (D21).
    """
    tokens_in = usage.get("input_tokens", 0) or 0
    tokens_out = usage.get("output_tokens", 0) or 0
    cache_write = usage.get("cache_creation_input_tokens", 0) or 0
    cache_read = usage.get("cache_read_input_tokens", 0) or 0
    prices = _COST_PER_TOKEN.get(model, {"in": 0.0, "out": 0.0})
    return Decimal(
        str(
            round(
                tokens_in * prices["in"]
                + cache_write * prices["in"] * 1.25
                + cache_read * prices["in"] * 0.1
                + tokens_out * prices["out"],
                8,
            )
        )
    )


def usage_dict(usage) -> dict[str, int]:
    """Pasa el objeto usage del SDK al dict que recibe compute_cost."""
    return {
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "cache_creation_input_tokens": getattr(usage, "cache_creation_input_tokens", 0) or 0,
        "cache_read_input_tokens": getattr(usage, "cache_read_input_tokens", 0) or 0,
    }


async def stream_turn(
    system: str,
    messages: list[dict],
    model: str,
    temperature: float,
) -> AsyncGenerator:
    """
    Yields str tokens until exhausted, then yields a dict with usage stats.

    Final dict shape: {tokens_in: int, tokens_out: int, cost_usd: Decimal}
    """
    kwargs: dict = {
        "model": model,
        "max_tokens": 1024,
        "system": system,
        "messages": messages,
    }
    if model not in _MODELS_NO_TEMPERATURE:
        kwargs["temperature"] = float(temperature)

    async with client.messages.stream(**kwargs) as stream:
        async for text in stream.text_stream:
            yield text

        final = await stream.get_final_message()
        usage = usage_dict(final.usage)
        tokens_in = usage["input_tokens"]
        tokens_out = usage["output_tokens"]
        cache_write = usage["cache_creation_input_tokens"]
        cache_read = usage["cache_read_input_tokens"]
        cost = compute_cost(model, usage)
        yield {
            "tokens_in": tokens_in + cache_write + cache_read,
            "tokens_out": tokens_out,
            "cost_usd": cost,
            "cache_write": cache_write,
            "cache_read": cache_read,
        }
