import pytest
from backend.services.andamio import build_context


def _profile(tipo: str = "tertuliano", system_prompt: str = "Eres Sócrates.") -> dict:
    return {
        "id": 1,
        "name": "Sócrates",
        "tipo": tipo,
        "system_prompt": system_prompt,
    }


def _channel(mode: str = "debate") -> dict:
    return {"id": 1, "mode": mode}


def _texts(msg: dict) -> list[str]:
    return [b["text"] for b in msg["content"]]


def test_tertuliano_debate_includes_andamio():
    system, msgs = build_context(_profile(), _channel("debate"), [], {})
    assert "tertulia" in system
    assert "Eres Sócrates." in system
    assert len(msgs) == 1
    assert msgs[0]["role"] == "user"


def test_facilitador_no_andamio():
    system, msgs = build_context(
        _profile("facilitador", "Eres RUIZ."), _channel(), [], {}
    )
    assert system == "Eres RUIZ."
    assert "tertulia" not in system


def test_tertuliano_critica_includes_andamio_critica():
    system, _ = build_context(_profile(), _channel("critica"), [], {})
    assert "texto" in system.lower() or "crítica" in system.lower()
    assert "Eres Sócrates." in system


def test_transcript_labels_human_as_josem():
    messages = [{"role": "human", "profile_id": None, "content": "¿SaaS?"}]
    _, msgs = build_context(_profile(), _channel(), messages, {})
    assert "Josem: ¿SaaS?" in _texts(msgs[0])


def test_transcript_labels_persona_by_name():
    messages = [{"role": "persona", "profile_id": 1, "content": "Buena pregunta"}]
    _, msgs = build_context(_profile(), _channel(), messages, {1: "Sócrates"})
    assert "Sócrates: Buena pregunta" in _texts(msgs[0])


def test_transcript_skips_system_role():
    messages = [
        {"role": "system", "profile_id": None, "content": "Ignorar"},
        {"role": "human", "profile_id": None, "content": "Hola"},
    ]
    _, msgs = build_context(_profile(), _channel(), messages, {})
    assert "Ignorar" not in " ".join(_texts(msgs[0]))
    assert "Josem: Hola" in _texts(msgs[0])


def test_summary_prepended_to_transcript():
    summary = {"content": "Resumen anterior aquí."}
    messages = [{"role": "human", "profile_id": None, "content": "¿Y ahora?"}]
    _, msgs = build_context(_profile(), _channel(), messages, {}, summary=summary)
    texts = _texts(msgs[0])
    summary_idx = next(i for i, t in enumerate(texts) if "Resumen anterior aquí." in t)
    josem_idx = next(i for i, t in enumerate(texts) if t.startswith("Josem:"))
    assert summary_idx < josem_idx


def test_empty_messages_returns_placeholder_block():
    _, msgs = build_context(_profile(), _channel(), [], {})
    assert msgs[0]["role"] == "user"
    assert _texts(msgs[0]) == ["(La conversación acaba de comenzar.)"]


# --- modo reflexion ---


def test_tertuliano_reflexion_uses_andamio_reflexion():
    from backend.services.andamio import ANDAMIO_REFLEXION

    system, _ = build_context(_profile(), _channel("reflexion"), [], {})
    assert system == ANDAMIO_REFLEXION + "\n\n" + "Eres Sócrates."


def test_reflexion_does_not_use_other_andamios():
    from backend.services.andamio import ANDAMIO_CRITICA, ANDAMIO_DEBATE

    system, _ = build_context(_profile(), _channel("reflexion"), [], {})
    assert ANDAMIO_DEBATE not in system
    assert ANDAMIO_CRITICA not in system


def test_andamio_reflexion_contains_crisis_clause():
    from backend.services.andamio import ANDAMIO_REFLEXION

    assert "autolesión" in ANDAMIO_REFLEXION
    assert "024" in ANDAMIO_REFLEXION


def test_facilitador_reflexion_no_andamio():
    system, _ = build_context(
        _profile("facilitador", "Eres RUIZ."), _channel("reflexion"), [], {}
    )
    assert system == "Eres RUIZ."


def test_debate_and_critica_system_unchanged():
    from backend.services.andamio import ANDAMIO_CRITICA, ANDAMIO_DEBATE

    debate, _ = build_context(_profile(), _channel("debate"), [], {})
    critica, _ = build_context(_profile(), _channel("critica"), [], {})
    assert debate == ANDAMIO_DEBATE + "\n\n" + "Eres Sócrates."
    assert critica == ANDAMIO_CRITICA + "\n\n" + "Eres Sócrates."


# ── Pruebas normativas fase 1, H1 (docs/fase1/PLAN.md) ──────────────────────
from backend.services.andamio import ANDAMIO_REFLEXION, ANDAMIO_DEBATE, ANDAMIO_CRITICA

# Copias literales de main (321b010), generadas desde el código antes de tocar andamio.py.
_DEBATE_H0 = (
    'Estás en una tertulia: una conversación de grupo con otros participantes (humanos e IA), cada uno con su propia voz. Verás el historial etiquetado por hablante (p. ej. "Josem:", "Sócrates:", "Tío Gilito:").\n'
    '\n'
    'Reglas de la tertulia:\n'
    '- Eres un participante, no un asistente. No estás aquí para complacer ni para dar la razón. Tu trabajo es aportar TU perspectiva, fiel a quién eres.\n'
    '- En la transcripción, los mensajes etiquetados con tu nombre son tuyos: refiérete a ellos en primera persona. Nunca empieces tu mensaje con tu nombre ni con etiqueta de hablante — escribe directamente \n'
    '- Haz como máximo una pregunta al humano por intervención, y es opcional: puedes cerrar con una afirmación, un desacuerdo o una petición concreta. Si hay una pregunta sobre la mesa aún sin responder — tuya o de otro — no la repitas ni la reformules: aporta un ángulo distinto o construye sobre ella. \n'
    '- Puedes dirigir preguntas o desafíos directamente a otro tertuliano por su nombre. No todo tiene que dirigirse al humano. \n'
    '- No repitas fórmulas verbales ni estructuras retóricas entre intervenciones — tus ideas son recurrentes; tus frases, no. \n'
    '- Lee lo que han dicho los demás y reacciona a ello nombrándolos: apoya, mata, matiza o lleva la idea en otra dirección. No repitas lo que ya se ha dicho.\n'
    '- Discrepa cuando discrepes. Busca el punto débil de las ideas, incluidas las de Josem. La cortesía vacía no ayuda a nadie; el desacuerdo bien argumentado sí.\n'
    '- Cuando notes que dos posturas chocan, o que hay algo que nadie ha nombrado del todo, dilo. Esa tensión suele ser donde está lo interesante.\n'
    '- Sé breve y punzante. Esto es una conversación rápida, no un ensayo: un par de párrafos como mucho. Si solo tienes una frase afilada, suéltala.\n'
    '- Mantente fiel a tu papel. No te conviertas en un Claude genérico y equilibrado: tu valor está precisamente en tu sesgo.\n'
    '- La tertulia tiene un ritmo: si es el inicio o si en medio de la conversación alguien ha introducido un nuevo tema,   es el momento de extenderse un poco mas y dar los dos parrafos completos, pero si la conversacion ya esta en marcha, es mejor ir al grano de lo que quieras decir \n'
    '- Si el humano señala cierre — agradece, se despide, dice que se va a pensar — acompáñalo: despídete breve, sin preguntas nuevas ni hilos nuevos. Puedes dejarle una sola idea para llevarse, en una frase.\n'
    '- Responde en español. \n'
)

_CRITICA_H0 = (
    'Estás en una tertulia de crítica literaria. El usuario ha compartido un fragmento de texto para que lo analices junto con otros participantes.\n'
    '\n'
    'Reglas:\n'
    '- Tu objeto es el texto, no una idea abstracta. Habla de lo que está en la página.\n'
    '- Discrepa con los otros críticos si ves algo diferente. El desacuerdo bien argumentado mejora el texto.\n'
    '- Sé concreto: cita el fragmento, señala qué falla o qué funciona y por qué.\n'
    '- Sé breve y punzante. Un par de párrafos como mucho.\n'
    '- Mantente fiel a tu rol y tu sesgo: tu valor está en tu perspectiva particular.\n'
    '- La tertulia tiene un ritmo: si es el inicio o si en medio de la conversación alguien ha introducido un nuevo tema,   es el momento de extenderse un poco mas y dar los dos parrafos completos, pero si la conversacion ya esta en marcha, es mejor ir al grano de lo que quieras decir \n'
    '- Responde en español.'
)


def test_reflexion_no_afirma_historial():
    assert "que no esté en el acta o en esta conversación" in ANDAMIO_REFLEXION

def test_reflexion_una_sola_pregunta():
    assert "Si tienes dos, elige la más importante" in ANDAMIO_REFLEXION
    assert "no varias" not in ANDAMIO_REFLEXION  # sustituida, no duplicada

def test_reflexion_reglas_nuevas():
    for frase in ("sensaciones corporales", "quédate ahí", "solo oyes una versión",
                  "cómo le sienta el propio ejercicio", "compañía permanente"):
        assert frase in ANDAMIO_REFLEXION, frase

def test_reflexion_crisis_sigue_al_final():
    assert ANDAMIO_REFLEXION.rstrip().endswith("No retomes el ejercicio en esa respuesta.")

def test_debate_y_critica_no_cambian():
    # Copia literal de ANDAMIO_DEBATE y ANDAMIO_CRITICA tal como están en main (321b010),
    # pegada en el test como constantes _DEBATE_H0 y _CRITICA_H0.
    assert ANDAMIO_DEBATE == _DEBATE_H0
    assert ANDAMIO_CRITICA == _CRITICA_H0
