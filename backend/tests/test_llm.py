from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


async def _aiter(*items):
    for item in items:
        yield item


@pytest.mark.asyncio
async def test_stream_turn_yields_tokens_then_usage():
    from backend.services.llm import stream_turn

    mock_final = MagicMock()
    mock_final.usage.input_tokens = 10
    mock_final.usage.output_tokens = 5
    mock_final.usage.cache_creation_input_tokens = 0
    mock_final.usage.cache_read_input_tokens = 0

    mock_ctx = MagicMock()
    mock_ctx.__aenter__ = AsyncMock(return_value=mock_ctx)
    mock_ctx.__aexit__ = AsyncMock(return_value=False)
    mock_ctx.text_stream = _aiter("Buena", " pregunta.")
    mock_ctx.get_final_message = AsyncMock(return_value=mock_final)

    with patch("backend.services.llm.client.messages.stream", return_value=mock_ctx):
        chunks = []
        async for chunk in stream_turn(
            system="Test",
            messages=[{"role": "user", "content": "hola"}],
            model="claude-haiku-4-5-20251001",
            temperature=0.7,
        ):
            chunks.append(chunk)

    assert chunks[0] == "Buena"
    assert chunks[1] == " pregunta."
    usage = chunks[2]
    assert isinstance(usage, dict)
    assert usage["tokens_in"] == 10
    assert usage["tokens_out"] == 5
    assert isinstance(usage["cost_usd"], Decimal)
    assert usage["cost_usd"] > 0


@pytest.mark.asyncio
async def test_stream_turn_cost_zero_for_unknown_model():
    from backend.services.llm import stream_turn

    mock_final = MagicMock()
    mock_final.usage.input_tokens = 5
    mock_final.usage.output_tokens = 3
    mock_final.usage.cache_creation_input_tokens = 0
    mock_final.usage.cache_read_input_tokens = 0

    mock_ctx = MagicMock()
    mock_ctx.__aenter__ = AsyncMock(return_value=mock_ctx)
    mock_ctx.__aexit__ = AsyncMock(return_value=False)
    mock_ctx.text_stream = _aiter("ok")
    mock_ctx.get_final_message = AsyncMock(return_value=mock_final)

    with patch("backend.services.llm.client.messages.stream", return_value=mock_ctx):
        chunks = []
        async for chunk in stream_turn(
            "s", [{"role": "user", "content": "x"}], "unknown-model", 0.5
        ):
            chunks.append(chunk)

    usage = chunks[-1]
    assert usage["cost_usd"] == Decimal("0")


# ── Pruebas normativas fase 1, H0 (docs/fase1/PLAN.md) ──────────────────────
from backend.services.llm import compute_cost

def test_opus_4_8_price():
    assert compute_cost("claude-opus-4-8", {"input_tokens": 1_000_000, "output_tokens": 0}) == Decimal("5")
    assert compute_cost("claude-opus-4-8", {"input_tokens": 0, "output_tokens": 1_000_000}) == Decimal("25")

def test_haiku_4_5_price():
    assert compute_cost("claude-haiku-4-5-20251001", {"input_tokens": 1_000_000, "output_tokens": 1_000_000}) == Decimal("6")

def test_cache_multipliers():
    # Sonnet 4.6: escritura ×1,25, lectura ×0,1
    c = compute_cost("claude-sonnet-4-6", {"input_tokens": 0, "output_tokens": 0,
                                           "cache_creation_input_tokens": 1_000_000,
                                           "cache_read_input_tokens": 1_000_000})
    assert c == Decimal("4.05")



# ── Pruebas normativas fase 1, H4 (D23) ─────────────────────────────────────
async def _stream_kwargs(model: str, temperature: float) -> dict:
    from backend.services.llm import stream_turn

    mock_final = MagicMock()
    mock_final.usage.input_tokens = 1
    mock_final.usage.output_tokens = 1
    mock_final.usage.cache_creation_input_tokens = 0
    mock_final.usage.cache_read_input_tokens = 0
    mock_ctx = MagicMock()
    mock_ctx.__aenter__ = AsyncMock(return_value=mock_ctx)
    mock_ctx.__aexit__ = AsyncMock(return_value=False)
    mock_ctx.text_stream = _aiter("x")
    mock_ctx.get_final_message = AsyncMock(return_value=mock_final)
    with patch("backend.services.llm.client.messages.stream", return_value=mock_ctx) as stream:
        [c async for c in stream_turn("S", [{"role": "user", "content": "h"}], model, temperature)]
    return stream.call_args.kwargs


@pytest.mark.asyncio
async def test_stream_turn_envia_temperature_a_sonnet():
    kwargs = await _stream_kwargs("claude-sonnet-4-6", 0.4)
    assert kwargs["temperature"] == 0.4


@pytest.mark.asyncio
async def test_stream_turn_no_envia_temperature_a_opus():
    kwargs = await _stream_kwargs("claude-opus-4-8", 0.4)
    assert "temperature" not in kwargs
