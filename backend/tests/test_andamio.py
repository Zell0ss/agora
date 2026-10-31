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
