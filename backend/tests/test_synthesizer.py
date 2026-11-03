import json
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest

CHANNEL = {"id": 2, "title": "Mis pensamientos", "mode": "reflexion"}
MODERADOR = {"system_prompt": "Eres Orson.", "model": "claude-sonnet-4-6", "temperature": 0.3}
ROSTER = [{"id": 1, "name": "Analista TCC"}]
ROWS = [
    {"role": "human", "speaker": None, "content": "Si no sale perfecto soy un fracaso."},
    {"role": "persona", "speaker": "Analista TCC", "content": "Eso suena a todo-o-nada."},
]

REFLEXION_SECTIONS = [
    "## Qué se planteó",
    "## Distorsiones identificadas",
    "## Patrones y su frecuencia",
    "## Reformulaciones útiles",
    "## Hilos abiertos",
]


async def _synthesize(mode: str) -> tuple[str, list[dict]]:
    from backend.services.synthesizer import run_synthesis

    sent: list[str] = []

    async def fake_stream(system, messages, model, temperature):
        sent.append(messages[0]["content"])
        yield "ok"

    base = "backend.services.synthesizer."
    with (
        patch(base + "get_channel", AsyncMock(return_value={**CHANNEL, "mode": mode})),
        patch(base + "get_moderador_profile", AsyncMock(return_value=MODERADOR)),
        patch(base + "get_full_transcript", AsyncMock(return_value=ROWS)),
        patch(base + "get_last_message_id", AsyncMock(return_value=2)),
        patch(base + "get_synthesis_cache", AsyncMock(return_value=None)),
        patch(base + "get_active_roster", AsyncMock(return_value=ROSTER)),
        patch(base + "save_synthesis", AsyncMock()),
        patch(base + "stream_turn", fake_stream),
        # H2 (D21): la síntesis registra su gasto y devuelve el total; aquí no interesa.
        patch(base + "insert_llm_usage", AsyncMock()),
        patch(base + "get_total_cost_usd", AsyncMock(return_value=Decimal("0"))),
    ):
        chunks = [c async for c in run_synthesis(2)]
    events = [json.loads(c.removeprefix("data: ")) for c in chunks]
    return sent[0], events


@pytest.mark.asyncio
async def test_reflexion_synthesis_uses_patterns_template():
    prompt, events = await _synthesize("reflexion")
    for section in REFLEXION_SECTIONS:
        assert section in prompt
    assert "## Posturas" not in prompt
    assert "gestalt" not in prompt.lower()
    assert "mode: reflexion" in prompt
    assert "Si no sale perfecto soy un fracaso." in prompt
    assert events[-1]["type"] == "done"


@pytest.mark.asyncio
async def test_reflexion_synthesis_asks_for_plain_markdown_without_code_fence():
    prompt, _ = await _synthesize("reflexion")
    assert "bloque de código" in prompt


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["debate", "critica"])
async def test_other_modes_keep_the_original_template(mode):
    prompt, _ = await _synthesize(mode)
    assert "## Posturas" in prompt
    assert "## El gestalt" in prompt
    for section in REFLEXION_SECTIONS:
        assert section not in prompt


# ── Pruebas normativas fase 1, H2 (docs/fase1/PLAN.md; D21) ─────────────────
_SYNTH_USAGE = {"tokens_in": 5000, "tokens_out": 800, "cost_usd": Decimal("0.027"),
                "cache_write": 0, "cache_read": 0}


async def _synthesize_h2(cached: dict | None):
    from backend.services.synthesizer import run_synthesis

    async def fake_stream(system, messages, model, temperature):
        yield "síntesis"
        yield dict(_SYNTH_USAGE)

    insert_usage = AsyncMock()
    base = "backend.services.synthesizer."
    with (
        patch(base + "get_channel", AsyncMock(return_value=CHANNEL)),
        patch(base + "get_moderador_profile", AsyncMock(return_value=MODERADOR)),
        patch(base + "get_full_transcript", AsyncMock(return_value=ROWS)),
        patch(base + "get_last_message_id", AsyncMock(return_value=2)),
        patch(base + "get_synthesis_cache", AsyncMock(return_value=cached)),
        patch(base + "get_active_roster", AsyncMock(return_value=ROSTER)),
        patch(base + "save_synthesis", AsyncMock()),
        patch(base + "stream_turn", fake_stream),
        patch(base + "insert_llm_usage", insert_usage),
        patch(base + "get_total_cost_usd", AsyncMock(return_value=Decimal("0.127"))),
    ):
        chunks = [c async for c in run_synthesis(2)]
    events = [json.loads(c.removeprefix("data: ")) for c in chunks]
    return events, insert_usage


@pytest.mark.asyncio
async def test_sintesis_registra_gasto_y_devuelve_total():
    events, insert_usage = await _synthesize_h2(cached=None)
    insert_usage.assert_called_once()
    kw = insert_usage.call_args.kwargs
    assert kw["channel_id"] == 2
    assert kw["kind"] == "sintesis"
    assert kw["model"] == MODERADOR["model"]
    assert kw["tokens_in"] == 5000 and kw["tokens_out"] == 800
    assert kw["cost_usd"] == Decimal("0.027")
    assert events[-1] == {"type": "done", "total_cost_usd": "0.127"}


@pytest.mark.asyncio
async def test_sintesis_cacheada_no_registra():
    events, insert_usage = await _synthesize_h2(cached={"up_to_msg_id": 2, "content": "previa"})
    insert_usage.assert_not_called()
    assert events[-1] == {"type": "done", "total_cost_usd": "0.127"}


# Regresión retoque H2.2: si el total falla, la síntesis termina igual con un done sin total.
@pytest.mark.asyncio
async def test_done_sin_total_si_falla_la_bd():
    from backend.services.synthesizer import run_synthesis

    async def fake_stream(system, messages, model, temperature):
        yield "síntesis"
        yield dict(_SYNTH_USAGE)

    base = "backend.services.synthesizer."
    with (
        patch(base + "get_channel", AsyncMock(return_value=CHANNEL)),
        patch(base + "get_moderador_profile", AsyncMock(return_value=MODERADOR)),
        patch(base + "get_full_transcript", AsyncMock(return_value=ROWS)),
        patch(base + "get_last_message_id", AsyncMock(return_value=2)),
        patch(base + "get_synthesis_cache", AsyncMock(return_value=None)),
        patch(base + "get_active_roster", AsyncMock(return_value=ROSTER)),
        patch(base + "save_synthesis", AsyncMock()) as save,
        patch(base + "stream_turn", fake_stream),
        patch(base + "insert_llm_usage", AsyncMock()),
        patch(base + "get_total_cost_usd", AsyncMock(side_effect=RuntimeError("BD caída"))),
    ):
        chunks = [c async for c in run_synthesis(2)]
    events = [json.loads(c.removeprefix("data: ")) for c in chunks]
    save.assert_called_once()
    assert events[-1] == {"type": "done"}
