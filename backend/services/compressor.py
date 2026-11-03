from anthropic import AsyncAnthropic

from backend.config import settings
from backend.db.queries.messages import (
    count_messages_after,
    get_latest_summary,
    get_messages_chunk,
    insert_llm_usage,
    insert_summary,
)
from backend.logger import logger
from backend.services.llm import _MODELS_NO_TEMPERATURE, compute_cost, usage_dict

COMPRESSION_THRESHOLD = 30
COMPRESSION_CHUNK = 20
ACTA_MAX_TOKENS = 800
_ACTA_GEN_TOKENS = 1200  # headroom over ACTA_MAX_TOKENS for generation

_client = AsyncAnthropic(api_key=settings.anthropic_api_key)

_SYSTEM = (
    "Eres el actualizador del acta de una tertulia. "
    "Tu tarea es devolver el acta completa y actualizada en markdown. "
    "Solo el acta, sin preámbulos ni comentarios fuera del acta."
)

_SYSTEM_REFLEXION = (
    "Eres el actualizador del acta de un espacio de reflexión personal uno a uno. "
    "Tu tarea es devolver el acta completa y actualizada en markdown. "
    "Solo el acta, sin preámbulos ni comentarios fuera del acta."
)

_INSTRUCTIONS = """\
Actualiza el siguiente acta de tertulia incorporando los mensajes nuevos.

INSTRUCCIONES:
- Conserva TODAS las entradas del acta anterior salvo que los mensajes nuevos \
las modifiquen, las resuelvan o las vuelvan irrelevantes.
- Devuelve el acta completa actualizada (no un delta, no un resumen del chunk).
- Toda posición, concesión u observación debe llevar nombre de hablante.
- El acta no debe superar aproximadamente {max_tokens} tokens. Si hay que condensar, \
hazlo primero en "Temas cerrados" y "Datos y referencias clave". \
Nunca recortes "Posiciones por hablante" ni "Desacuerdos abiertos".
- Redacta el acta en español.
"""

# Reglas propias de reflexion: el acta hace de memoria de patrones del canal (D4 del encargo),
# así que "Patrones recurrentes" acumula y nunca se poda por no aparecer en mensajes nuevos.
_INSTRUCTIONS_REFLEXION = """\
Actualiza el siguiente acta de una conversación de reflexión personal incorporando \
los mensajes nuevos.

INSTRUCCIONES:
- Conserva TODAS las entradas del acta anterior salvo que los mensajes nuevos \
las modifiquen, las resuelvan o las vuelvan irrelevantes.
- Devuelve el acta completa actualizada (no un delta, no un resumen del chunk).
- Registra en "Patrones recurrentes" solo lo que aparezca de forma explícita en los \
mensajes o en el acta anterior. No infieras historia previa. Indica para cada patrón \
en cuántas situaciones distintas ha aparecido; no elimines un patrón solo porque no \
salga en los mensajes nuevos.
- Atribuye cada situación, distorsión o reformulación a quien la planteó.
- El acta no debe superar aproximadamente {max_tokens} tokens. Si hay que condensar, \
hazlo primero en "Situaciones y emociones planteadas" y "Hilos abiertos para retomar". \
Nunca recortes "Distorsiones identificadas" ni "Patrones recurrentes".
- Redacta el acta en español.
"""

_FORMAT_DEBATE = """\
Formato del acta (modo debate):

## Tema y arranque
(1-2 frases: de qué va la tertulia y cómo se planteó)

## Posiciones por hablante
- **Nombre:** (postura actual, 1-3 frases)

## Desacuerdos abiertos
- (punto de fricción no resuelto, quién está en cada lado)

## Concesiones y giros
- (quién cambió de postura o cedió en qué)

## Temas cerrados
- (acuerdos alcanzados o líneas abandonadas)

## Datos y referencias clave
- (hechos, ejemplos, citas o referencias que podrían reaparecer)
"""

_FORMAT_CRITICA = """\
Formato del acta (modo critica):

## Texto y objetivo
(qué texto se está criticando y qué pidió el autor)

## Observaciones por crítico
- **Nombre:** (sus señalamientos principales vigentes)

## Sugerencias sobre la mesa
- (propuestas de cambio concretas aún no resueltas)

## Decisiones del autor
- (qué ha aceptado, rechazado o aplazado)

## Fragmentos clave citados
- (pasajes del texto que se han discutido, identificados brevemente)
"""


_FORMAT_REFLEXION = """\
Formato del acta (modo reflexion):

## Situaciones y emociones planteadas
- (situación y emoción que planteó el usuario, con fecha o momento si se conoce)

## Distorsiones identificadas
- (distorsión cognitiva nombrada y el pensamiento concreto que la ilustra)

## Patrones recurrentes
- (patrón, en cuántas situaciones distintas ha aparecido y en qué contextos)

## Reformulaciones y su acogida
- (reformulación propuesta y si el usuario la aceptó, la ajustó o la rechazó)

## Hilos abiertos para retomar
- (preguntas o temas que quedaron pendientes)
"""

_MODES = {
    "debate": (_INSTRUCTIONS, _FORMAT_DEBATE, _SYSTEM),
    "critica": (_INSTRUCTIONS, _FORMAT_CRITICA, _SYSTEM),
    "reflexion": (_INSTRUCTIONS_REFLEXION, _FORMAT_REFLEXION, _SYSTEM_REFLEXION),
}


def _build_user_message(
    previous_acta: str | None,
    chunk: list[dict],
    mode: str,
) -> str:
    lines = [
        f"{m['profile_name'] or m['role']}: {m['content']}"
        for m in chunk
        if m["role"] != "system"
    ]
    mensajes_nuevos = "\n".join(lines)

    # Modo desconocido → formato de debate, como antes de existir reflexion.
    instructions_tpl, fmt, _ = _MODES.get(mode, _MODES["debate"])
    instructions = instructions_tpl.format(max_tokens=ACTA_MAX_TOKENS)

    if previous_acta:
        acta_block = f"<acta_anterior>\n{previous_acta}\n</acta_anterior>"
    else:
        acta_block = "<acta_anterior>\nNo hay acta anterior. Genera el acta desde cero.</acta_anterior>"

    return (
        f"{instructions}\n"
        f"{acta_block}\n\n"
        f"<mensajes_nuevos>\n{mensajes_nuevos}\n</mensajes_nuevos>\n\n"
        f"{fmt}"
    )


def _compressor_model(mode: str) -> str:
    # D19: Sonnet en reflexion (un acta que inventa historia contamina las respuestas
    # siguientes); Haiku en debate/critica. Ambos sobrescribibles por entorno.
    if mode == "reflexion":
        return settings.compressor_model_reflexion
    return settings.compressor_model_default


async def _update_acta(
    previous_acta: str | None,
    chunk: list[dict],
    mode: str,
    channel_id: int | None = None,
) -> str:
    """Devuelve el texto del acta. Con channel_id, registra antes el gasto de la llamada (D21)."""
    user_msg = _build_user_message(previous_acta, chunk, mode)
    system = _MODES.get(mode, _MODES["debate"])[2]
    model = _compressor_model(mode)
    kwargs: dict = {
        "model": model,
        "max_tokens": _ACTA_GEN_TOKENS,
        "system": system,
        "messages": [{"role": "user", "content": user_msg}],
    }
    if model not in _MODELS_NO_TEMPERATURE:
        kwargs["temperature"] = 0.2
    response = await _client.messages.create(**kwargs)
    # Se registra antes de mirar el texto: un acta vacía también se ha pagado.
    if channel_id is not None:
        await _record_usage(channel_id, model, response)
    return response.content[0].text


async def _record_usage(channel_id: int, model: str, response) -> None:
    # D21: el gasto del compresor suma al total del canal. Fail-open: un fallo al
    # registrarlo no puede romper el turno.
    try:
        usage = usage_dict(response.usage)
        await insert_llm_usage(
            channel_id=channel_id,
            kind="compresion",
            model=model,
            tokens_in=usage["input_tokens"]
            + usage["cache_creation_input_tokens"]
            + usage["cache_read_input_tokens"],
            tokens_out=usage["output_tokens"],
            cost_usd=compute_cost(model, usage),
        )
    except Exception as exc:
        logger.error(
            "compressor: no se pudo registrar el gasto channel_id={} model={}: {}",
            channel_id,
            model,
            exc,
        )


async def maybe_compress(channel_id: int, mode: str = "debate") -> None:
    summary = await get_latest_summary(channel_id)
    after_id = summary["covers_up_to_msg_id"] if summary else None
    count = await count_messages_after(channel_id, after_id)
    if count < COMPRESSION_THRESHOLD:
        return

    chunk = await get_messages_chunk(channel_id, after_id, limit=COMPRESSION_CHUNK)
    if not chunk:
        return

    previous_acta: str | None = summary["content"] if summary else None

    model = _compressor_model(mode)
    try:
        new_acta = await _update_acta(previous_acta, chunk, mode, channel_id=channel_id)
    except Exception as exc:
        logger.error(
            "compressor: fallo al actualizar acta channel_id={} model={} — turno continúa sin comprimir: {}",
            channel_id,
            model,
            exc,
        )
        return


    if not new_acta or not new_acta.strip():
        logger.warning(
            "compressor: acta vacía devuelta por {} channel_id={} — descartada",
            model,
            channel_id,
        )
        return

    last_id = chunk[-1]["id"]
    await insert_summary(channel_id, new_acta, covers_up_to_msg_id=last_id)

    logger.info(
        "compressor: acta actualizada channel_id={} model={} covers_up_to={} "
        "acta_anterior_chars={} acta_nueva_chars={}",
        channel_id,
        model,
        last_id,
        len(previous_acta) if previous_acta else 0,
        len(new_acta),
    )
    logger.debug("compressor: acta resultante channel_id={}:\n{}", channel_id, new_acta)
