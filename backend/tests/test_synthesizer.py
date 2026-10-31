import json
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
