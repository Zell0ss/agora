# Pruebas normativas fase 1, H4 (D24): prompt flexible del Analista TCC y --update.
import importlib.util
from pathlib import Path

_PATH = Path(__file__).resolve().parents[2] / "scripts" / "seed_analista_tcc.py"
_spec = importlib.util.spec_from_file_location("seed_analista_tcc", _PATH)
seed = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(seed)

SYSTEM_PROMPT = seed.SYSTEM_PROMPT
PROFILE = seed.PROFILE
PROFILE_OPUS = seed.PROFILE_OPUS


def test_prompt_flexible():
    assert "no todos en cada respuesta" in SYSTEM_PROMPT
    assert "solo después de que Josem haya respondido" in SYSTEM_PROMPT
    assert "Estructura de respuesta:" not in SYSTEM_PROMPT
    assert "Ejemplo de tono" in SYSTEM_PROMPT


def test_clon_mismo_prompt():
    assert PROFILE_OPUS["system_prompt"] == PROFILE["system_prompt"]


def _fake_api(profiles: list[dict]):
    calls = []

    def request(url, data=None, method=None):
        calls.append((method or ("POST" if data is not None else "GET"), url, data))
        if url.endswith("/profiles") and data is None:
            return profiles
        return {}

    return request, calls


def test_update_sustituye_solo_el_bloque():
    old = "ANTES\n\n" + seed.OLD_BLOCK + "\n\nDESPUÉS"
    new = seed.replace_block(old)
    assert new == "ANTES\n\n" + seed.NEW_BLOCK + "\n\nDESPUÉS"

    request, calls = _fake_api([{"id": 12, "name": "Analista TCC", "system_prompt": old}])
    seed.update_profiles("http://x", request=request)
    patches = [c for c in calls if c[0] == "PATCH"]
    assert patches == [("PATCH", "http://x/profiles/12", {"system_prompt": new})]


def test_update_no_toca_prompt_editado():
    edited = "Prompt editado a mano en el editor, sin el bloque antiguo."
    assert seed.replace_block(edited) is None
    request, calls = _fake_api([{"id": 12, "name": "Analista TCC", "system_prompt": edited}])
    seed.update_profiles("http://x", request=request)
    assert not [c for c in calls if c[0] == "PATCH"]


def test_update_idempotente():
    assert seed.replace_block(SYSTEM_PROMPT) is None
    request, calls = _fake_api([
        {"id": 12, "name": "Analista TCC", "system_prompt": SYSTEM_PROMPT},
        {"id": 13, "name": "Analista TCC (Opus)", "system_prompt": SYSTEM_PROMPT},
    ])
    seed.update_profiles("http://x", request=request)
    assert not [c for c in calls if c[0] == "PATCH"]


def test_update_ignora_otros_perfiles():
    # Regresión: solo los dos analistas; otro perfil con el bloque antiguo no se toca.
    old = seed.OLD_BLOCK
    request, calls = _fake_api([{"id": 6, "name": "Orson", "system_prompt": old}])
    seed.update_profiles("http://x", request=request)
    assert not [c for c in calls if c[0] == "PATCH"]


# ── Pruebas normativas retoque H4.1 (H4-revision.md §2.2) ───────────────────
def test_prompt_sin_estructurada():
    assert "de forma estructurada" not in SYSTEM_PROMPT


def test_update_sustituye_tambien_la_primera_linea():
    # El prompt tal como se dio de alta antes de D24 (los dos textos antiguos).
    old_prompt = SYSTEM_PROMPT.replace(seed.NEW_FIRST, seed.OLD_FIRST).replace(seed.NEW_BLOCK, seed.OLD_BLOCK)
    assert seed.OLD_FIRST in old_prompt and seed.OLD_BLOCK in old_prompt
    new = seed.replace_block(old_prompt)
    assert seed.OLD_FIRST not in new and seed.OLD_BLOCK not in new
    assert new == SYSTEM_PROMPT


def test_update_sustituciones_independientes():
    # Regresión: con solo uno de los textos antiguos, cambia ese y el otro se queda como está.
    solo_linea = SYSTEM_PROMPT.replace(seed.NEW_FIRST, seed.OLD_FIRST)
    assert seed.replace_block(solo_linea) == SYSTEM_PROMPT
    solo_bloque = "Prompt editado.\n\n" + seed.OLD_BLOCK
    assert seed.replace_block(solo_bloque) == "Prompt editado.\n\n" + seed.NEW_BLOCK
