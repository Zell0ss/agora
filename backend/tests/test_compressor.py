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


# ── Pruebas normativas fase 1, H1 (docs/fase1/PLAN.md; modelo del compresor según
#    H0-revision.md §2.1, y H4/D23: solo Opus está en _MODELS_NO_TEMPERATURE) ─────
from backend.services.compressor import _INSTRUCTIONS, _INSTRUCTIONS_REFLEXION

# Copia literal de main (321b010), generada desde el código antes de tocar compressor.py.
_INSTRUCTIONS_H0 = (
    'Actualiza el siguiente acta de tertulia incorporando los mensajes nuevos.\n'
    '\n'
    'INSTRUCCIONES:\n'
    '- Conserva TODAS las entradas del acta anterior salvo que los mensajes nuevos las modifiquen, las resuelvan o las vuelvan irrelevantes.\n'
    '- Devuelve el acta completa actualizada (no un delta, no un resumen del chunk).\n'
    '- Toda posición, concesión u observación debe llevar nombre de hablante.\n'
    '- El acta no debe superar aproximadamente {max_tokens} tokens. Si hay que condensar, hazlo primero en "Temas cerrados" y "Datos y referencias clave". Nunca recortes "Posiciones por hablante" ni "Desacuerdos abiertos".\n'
    '- Redacta el acta en español.\n'
)


def test_instrucciones_reflexion_no_infieren():
    assert "No infieras historia previa" in _INSTRUCTIONS_REFLEXION
    assert "en cuántas situaciones distintas" in _INSTRUCTIONS_REFLEXION


def test_instrucciones_debate_no_cambian():
    assert _INSTRUCTIONS == _INSTRUCTIONS_H0  # copia literal de main


def _ok_create() -> AsyncMock:
    return AsyncMock(
        return_value=type("R", (), {"content": [type("C", (), {"text": "ACTA"})()]})()
    )


async def _compress_capturing(mode: str, create: AsyncMock) -> None:
    from backend.services.compressor import maybe_compress

    with (
        patch("backend.services.compressor._client", _fake_client(create)),
        patch("backend.services.compressor.get_latest_summary", AsyncMock(return_value=None)),
        patch("backend.services.compressor.count_messages_after", AsyncMock(return_value=30)),
        patch("backend.services.compressor.get_messages_chunk", AsyncMock(return_value=_CHUNK)),
        patch("backend.services.compressor.insert_summary", AsyncMock(return_value=1)),
    ):
        await maybe_compress(1, mode=mode)


@pytest.mark.asyncio
async def test_modelo_reflexion_es_sonnet_por_defecto():
    create = _ok_create()
    await _compress_capturing("reflexion", create)
    kwargs = create.call_args.kwargs
    assert kwargs["model"] == "claude-sonnet-4-6"
    # H4 (D23) sustituye a H0-revision §2.1: Sonnet 4.6 acepta temperature (H3.0).
    assert kwargs["temperature"] == 0.2


@pytest.mark.asyncio
async def test_modelo_debate_y_critica_es_haiku():
    for mode in ("debate", "critica"):
        create = _ok_create()
        await _compress_capturing(mode, create)
        kwargs = create.call_args.kwargs
        assert kwargs["model"] == "claude-haiku-4-5-20251001", mode
        assert kwargs["temperature"] == 0.2, mode


@pytest.mark.asyncio
async def test_modelo_reflexion_configurable():
    from backend.config import settings

    create = _ok_create()
    with patch.object(settings, "compressor_model_reflexion", "claude-opus-4-8"):
        await _compress_capturing("reflexion", create)
    kwargs = create.call_args.kwargs
    assert kwargs["model"] == "claude-opus-4-8"
    assert "temperature" not in kwargs


@pytest.mark.asyncio
async def test_fail_open_sigue():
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
    ins.assert_not_called()


# ── Pruebas normativas fase 1, H2 (docs/fase1/PLAN.md; D21) ─────────────────
from decimal import Decimal

_USAGE = {"input_tokens": 1000, "output_tokens": 200,
          "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}


def _create_returning(text: str) -> AsyncMock:
    usage = type("U", (), dict(_USAGE))()
    resp = type("R", (), {"content": [type("C", (), {"text": text})()], "usage": usage})()
    return AsyncMock(return_value=resp)


async def _compress_h2(mode: str, create: AsyncMock, insert_usage: AsyncMock):
    from backend.services.compressor import maybe_compress

    with (
        patch("backend.services.compressor._client", _fake_client(create)),
        patch("backend.services.compressor.get_latest_summary", AsyncMock(return_value=None)),
        patch("backend.services.compressor.count_messages_after", AsyncMock(return_value=30)),
        patch("backend.services.compressor.get_messages_chunk", AsyncMock(return_value=_CHUNK)),
        patch("backend.services.compressor.insert_summary", AsyncMock(return_value=1)) as ins,
        patch("backend.services.compressor.insert_llm_usage", insert_usage),
    ):
        await maybe_compress(7, mode=mode)
    return ins


@pytest.mark.asyncio
async def test_compresion_registra_gasto():
    from backend.services.llm import compute_cost

    for mode, model in (("reflexion", "claude-sonnet-4-6"), ("debate", "claude-haiku-4-5-20251001")):
        insert_usage = AsyncMock()
        await _compress_h2(mode, _create_returning("ACTA"), insert_usage)
        insert_usage.assert_called_once()
        kw = insert_usage.call_args.kwargs
        assert kw["channel_id"] == 7
        assert kw["kind"] == "compresion"
        assert kw["model"] == model
        assert kw["cost_usd"] == compute_cost(model, _USAGE)
        assert kw["cost_usd"] > Decimal("0")


@pytest.mark.asyncio
async def test_acta_vacia_registra_gasto():
    insert_usage = AsyncMock()
    ins = await _compress_h2("reflexion", _create_returning(""), insert_usage)
    ins.assert_not_called()
    insert_usage.assert_called_once()


@pytest.mark.asyncio
async def test_excepcion_no_registra_gasto():
    insert_usage = AsyncMock()
    ins = await _compress_h2("reflexion", AsyncMock(side_effect=RuntimeError("API caída")), insert_usage)
    ins.assert_not_called()
    insert_usage.assert_not_called()


@pytest.mark.asyncio
async def test_fallo_al_registrar_no_rompe():
    insert_usage = AsyncMock(side_effect=RuntimeError("BD caída"))
    ins = await _compress_h2("reflexion", _create_returning("ACTA"), insert_usage)  # no debe lanzar
    ins.assert_called_once_with(7, "ACTA", covers_up_to_msg_id=2)


# ── Prueba normativa fase 1, H4 ─────────────────────────────────────────────
def test_plantilla_reflexion_dice_josem():
    from backend.services.compressor import _FORMAT_REFLEXION

    assert "usuario" not in _FORMAT_REFLEXION.lower()
