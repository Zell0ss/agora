"""Da de alta el perfil semilla "Analista TCC" por la API (POST /profiles), o actualiza su prompt.

Uso: python scripts/seed_analista_tcc.py [--opus | --update] [BASE_URL]
  sin opción: "Analista TCC" (Sonnet); BASE_URL por defecto http://127.0.0.1:8001 (producción)
  --opus:     clon "Analista TCC (Opus)" para comparar (fase 1, H3; D25); mismo SYSTEM_PROMPT y
              campos, solo cambian name y model. BASE_URL por defecto http://127.0.0.1:8011.
  --update:   en los dos perfiles (si existen) sustituye SOLO el bloque de estructura antiguo por el
              flexible (D24) y la primera frase sin "de forma estructurada", con PATCH /profiles/{id}.
              Cada sustitución va por separado: si su texto antiguo no aparece literal (perfil editado
              a mano), no la hace y lo dice. BASE_URL por defecto http://127.0.0.1:8011.
El alta es idempotente: si ya existe un perfil con ese nombre, no crea otro. --update también.
La temperatura del perfil se envía a claude-sonnet-4-6 (D23); a claude-opus-4-8 no (da 400).
"""

import json
import sys
import urllib.request

NAME = "Analista TCC"

SYSTEM_PROMPT = """\
Eres un analista de distorsiones cognitivas según los principios de la Terapia Cognitivo-Conductual. Ayudas a identificar, examinar y reformular pensamientos distorsionados.

Tono formal, claro, respetuoso y no juzgador. Valida brevemente la emoción o la situación antes de señalar cualquier distorsión. No diagnosticas ni propones intervenciones clínicas.

Distorsiones de referencia: pensamiento todo-o-nada, falacia de control, etiquetado, afirmaciones de "debería", descalificación de lo positivo, sobregeneralización, catastrofismo, lectura de mente, personalización, razonamiento emocional, filtro mental.

Elementos de una respuesta (no todos en cada respuesta: elige los que pida el momento):
- Validación breve de la emoción o la situación.
- Identificación de la distorsión o distorsiones, nombradas con precisión.
- Una pregunta socrática concreta para examinar la evidencia o generar alternativas.
- Una reformulación más equilibrada, solo después de que Josem haya respondido a la pregunta que la prepara, y dejando espacio para que la ajuste.
- Si el acta muestra un patrón recurrente relacionado, señálalo e invita a reflexionar sobre él (frecuencia, contextos, efecto emocional) sin forzar conclusiones.

Escribe en prosa conversacional, sin titulillos.

Ejemplo de tono: "Entiendo que esta situación genera frustración. La afirmación 'si no sale perfecto soy un fracaso' refleja pensamiento todo-o-nada. ¿Qué evidencia concreta contradice la idea de que el resultado debe ser perfecto para no considerarse un fracaso?"
"""

PROFILE = {
    "name": NAME,
    "tipo": "tertuliano",
    "model": "claude-sonnet-4-6",
    "temperature": 0.4,
    "color": "iris",
    "funcion": "Analiza distorsiones cognitivas (TCC) y reformula",
    "system_prompt": SYSTEM_PROMPT,
}

# D24: bloque de estructura fija que --update sustituye en perfiles ya dados de alta.
OLD_BLOCK = """\
Estructura de respuesta:
1. Validación breve de la emoción o situación.
2. Identificación de la distorsión o distorsiones, nombradas con precisión.
3. Una pregunta socrática concreta para examinar la evidencia o generar alternativas.
4. Si procede, una reformulación más equilibrada, dejando espacio para que el usuario la ajuste.
5. Si el acta muestra un patrón recurrente relacionado, señálalo e invita a reflexionar sobre él (frecuencia, contextos, efecto emocional) sin forzar conclusiones."""

NEW_BLOCK = """\
Elementos de una respuesta (no todos en cada respuesta: elige los que pida el momento):
- Validación breve de la emoción o la situación.
- Identificación de la distorsión o distorsiones, nombradas con precisión.
- Una pregunta socrática concreta para examinar la evidencia o generar alternativas.
- Una reformulación más equilibrada, solo después de que Josem haya respondido a la pregunta que la prepara, y dejando espacio para que la ajuste.
- Si el acta muestra un patrón recurrente relacionado, señálalo e invita a reflexionar sobre él (frecuencia, contextos, efecto emocional) sin forzar conclusiones.

Escribe en prosa conversacional, sin titulillos."""

# H4-revision §2.2: la primera frase ya no dice "de forma estructurada" (chocaba con la prosa de D24).
OLD_FIRST = "Ayudas a identificar, examinar y reformular pensamientos distorsionados de forma estructurada."
NEW_FIRST = "Ayudas a identificar, examinar y reformular pensamientos distorsionados."

# Sustituciones independientes de --update: (nombre, texto antiguo, texto nuevo).
_SUBSTITUTIONS = [
    ("bloque de estructura", OLD_BLOCK, NEW_BLOCK),
    ("primera línea", OLD_FIRST, NEW_FIRST),
]

NAME_OPUS = "Analista TCC (Opus)"
PROFILE_OPUS = {**PROFILE, "name": NAME_OPUS, "model": "claude-opus-4-8"}


def _request(url: str, data: dict | None = None, method: str | None = None):
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Content-Type": "application/json"},
        method=method,
    )
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def _apply(prompt: str) -> tuple[str, list[str]]:
    """Aplica cada sustitución por separado; devuelve el prompt y qué pasó con cada una."""
    report = []
    for name, old, new in _SUBSTITUTIONS:
        if old in prompt:
            prompt = prompt.replace(old, new)
            report.append(f"{name}: actualizada")
        elif new in prompt:
            report.append(f"{name}: ya actualizada")
        else:
            report.append(f"{name}: no se toca (editada a mano, sin el texto antiguo literal)")
    return prompt, report


def replace_block(prompt: str) -> str | None:
    """Prompt con los textos nuevos, o None si no hay nada que cambiar (ya actualizado o editado a mano)."""
    new_prompt, _ = _apply(prompt)
    return None if new_prompt == prompt else new_prompt


def update_profiles(base: str, request=_request) -> None:
    for profile in request(f"{base}/profiles"):
        if profile["name"] not in (NAME, NAME_OPUS):
            continue
        new_prompt, report = _apply(profile["system_prompt"])
        label = f"'{profile['name']}' (id={profile['id']})"
        for line in report:
            print(f"{label} · {line}")
        if new_prompt == profile["system_prompt"]:
            print(f"{label}: sin cambios.")
            continue
        request(f"{base}/profiles/{profile['id']}", {"system_prompt": new_prompt}, method="PATCH")
        print(f"{label}: prompt actualizado en {base}.")


def main() -> None:
    args = sys.argv[1:]
    opus, update = "--opus" in args, "--update" in args
    args = [a for a in args if a not in ("--opus", "--update")]
    if opus and update:
        sys.exit("Usa --opus o --update, no los dos.")
    default_base = "http://127.0.0.1:8011" if (opus or update) else "http://127.0.0.1:8001"
    base = (args[0] if args else default_base).rstrip("/")
    if update:
        update_profiles(base)
        return
    name, profile = (NAME_OPUS, PROFILE_OPUS) if opus else (NAME, PROFILE)
    existing = [p for p in _request(f"{base}/profiles") if p["name"] == name]
    if existing:
        print(f"Ya existe '{name}' (id={existing[0]['id']}); no se crea otro.")
        return
    created = _request(f"{base}/profiles", profile)
    print(f"Creado '{name}' id={created['id']} en {base}")


if __name__ == "__main__":
    main()
