import pytest
from unittest.mock import AsyncMock, patch


@pytest.mark.asyncio
async def test_maybe_compress_skips_when_below_threshold():
    from backend.services.compressor import maybe_compress

    with (
        patch(
            "backend.services.compressor.get_latest_summary",
            AsyncMock(return_value=None),
        ),
        patch(
            "backend.services.compressor.count_messages_after",
            AsyncMock(return_value=5),
        ),
        patch("backend.services.compressor.get_messages_chunk") as mock_chunk,
        patch("backend.services.compressor.insert_summary") as mock_insert,
    ):
        await maybe_compress(1)
        mock_chunk.assert_not_called()
        mock_insert.assert_not_called()


@pytest.mark.asyncio
async def test_maybe_compress_compresses_when_at_threshold():
    from backend.services.compressor import maybe_compress

    mock_chunk = [
        {"id": 1, "role": "human", "profile_name": None, "content": "Hola"},
        {
            "id": 2,
            "role": "persona",
            "profile_name": "Sócrates",
            "content": "Buena pregunta.",
        },
    ]

    with (
        patch(
            "backend.services.compressor.get_latest_summary",
            AsyncMock(return_value=None),
        ),
        patch(
            "backend.services.compressor.count_messages_after",
            AsyncMock(return_value=30),
        ),
        patch(
            "backend.services.compressor.get_messages_chunk",
            AsyncMock(return_value=mock_chunk),
        ),
        patch(
            "backend.services.compressor._update_acta",
            AsyncMock(return_value="Resumen del debate."),
        ),
        patch(
            "backend.services.compressor.insert_summary",
            AsyncMock(return_value=1),
        ) as mock_insert,
    ):
        await maybe_compress(1)
        mock_insert.assert_called_once_with(
            1, "Resumen del debate.", covers_up_to_msg_id=2
        )


@pytest.mark.asyncio
async def test_maybe_compress_uses_summary_after_id():
    from backend.services.compressor import maybe_compress

    mock_summary = {"id": 1, "covers_up_to_msg_id": 50, "content": "Prev summary"}

    with (
        patch(
            "backend.services.compressor.get_latest_summary",
            AsyncMock(return_value=mock_summary),
        ),
        patch(
            "backend.services.compressor.count_messages_after",
            AsyncMock(return_value=5),
        ) as mock_count,
        patch("backend.services.compressor.insert_summary") as mock_insert,
    ):
        await maybe_compress(1)
        mock_count.assert_called_once_with(1, 50)
        mock_insert.assert_not_called()


# --- modo reflexion ---

REFLEXION_SECTIONS = [
    "## Situaciones y emociones planteadas",
    "## Distorsiones identificadas",
    "## Patrones recurrentes",
    "## Reformulaciones y su acogida",
    "## Hilos abiertos para retomar",
]

_CHUNK = [
    {"id": 1, "role": "human", "profile_name": None, "content": "Me siento un fracaso."},
    {
        "id": 2,
        "role": "persona",
        "profile_name": "Analista TCC",
        "content": "Entiendo la frustración.",
    },
]


def _fake_client(create: AsyncMock):
    from unittest.mock import MagicMock

    client = MagicMock()
    client.messages.create = create
    return client


def _sent_prompt(create: AsyncMock) -> str:
    return create.call_args.kwargs["messages"][0]["content"]


def test_reflexion_prompt_has_the_five_sections():
    from backend.services.compressor import _build_user_message

    prompt = _build_user_message(None, _CHUNK, "reflexion")
    for section in REFLEXION_SECTIONS:
        assert section in prompt


def test_reflexion_prompt_drops_debate_only_rules():
    from backend.services.compressor import _build_user_message

    prompt = _build_user_message(None, _CHUNK, "reflexion")
    assert "## Posiciones por hablante" not in prompt
    assert "Desacuerdos abiertos" not in prompt


def test_reflexion_prompt_keeps_previous_acta_and_patterns():
    from backend.services.compressor import _build_user_message

    prompt = _build_user_message("ACTA PREVIA", _CHUNK, "reflexion")
    assert "<acta_anterior>\nACTA PREVIA\n</acta_anterior>" in prompt
    assert "Conserva TODAS las entradas" in prompt
    assert "no elimines un patrón" in prompt.lower()
    assert "## Patrones recurrentes" in prompt


def test_debate_and_critica_formats_intact():
    from backend.services.compressor import _build_user_message

    debate = _build_user_message(None, _CHUNK, "debate")
    critica = _build_user_message(None, _CHUNK, "critica")
    assert "## Posiciones por hablante" in debate
    assert "## Texto y objetivo" in critica
    for section in REFLEXION_SECTIONS:
        assert section not in debate
        assert section not in critica


@pytest.mark.asyncio
async def test_reflexion_compress_sends_reflexion_prompt_and_stores_acta():
    from backend.services.compressor import maybe_compress

    create = AsyncMock(
        return_value=type("R", (), {"content": [type("C", (), {"text": "ACTA NUEVA"})()]})()
    )
    with (
        patch("backend.services.compressor._client", _fake_client(create)),
        patch("backend.services.compressor.get_latest_summary", AsyncMock(return_value=None)),
        patch("backend.services.compressor.count_messages_after", AsyncMock(return_value=30)),
        patch("backend.services.compressor.get_messages_chunk", AsyncMock(return_value=_CHUNK)),
        patch("backend.services.compressor.insert_summary", AsyncMock(return_value=1)) as ins,
    ):
        await maybe_compress(1, mode="reflexion")

    assert "## Patrones recurrentes" in _sent_prompt(create)
    ins.assert_called_once_with(1, "ACTA NUEVA", covers_up_to_msg_id=2)


@pytest.mark.asyncio
async def test_reflexion_compress_fails_open():
    from backend.services.compressor import maybe_compress

    create = AsyncMock(side_effect=RuntimeError("API caída"))
    with (
        patch("backend.services.compressor._client", _fake_client(create)),
        patch("backend.services.compressor.get_latest_summary", AsyncMock(return_value=None)),
        patch("backend.services.compressor.count_messages_after", AsyncMock(return_value=30)),
        patch("backend.services.compressor.get_messages_chunk", AsyncMock(return_value=_CHUNK)),
        patch("backend.services.compressor.insert_summary", AsyncMock()) as ins,
    ):
        await maybe_compress(1, mode="reflexion")  # no debe lanzar

    create.assert_called_once()
    assert "## Patrones recurrentes" in _sent_prompt(create)
    ins.assert_not_called()
