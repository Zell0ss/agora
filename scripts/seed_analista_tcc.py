"""Da de alta el perfil semilla "Analista TCC" por la API (POST /profiles).

Uso: python scripts/seed_analista_tcc.py [--opus] [BASE_URL]
  sin --opus: "Analista TCC" (Sonnet); BASE_URL por defecto http://127.0.0.1:8001 (producción)
  con --opus: clon "Analista TCC (Opus)" para comparar en la fase 1, H3; mismo SYSTEM_PROMPT y
              campos, solo cambian name y model. BASE_URL por defecto http://127.0.0.1:8011
              (backend de desarrollo, tertulia_dev): a producción solo si Josem lo decide.
Es idempotente: si ya existe un perfil con ese nombre, no crea otro.
La temperatura se guarda en el perfil, pero llm.py no la envía a claude-sonnet-4-6 ni a claude-opus-4-8.
"""

import json
import sys
import urllib.request

NAME = "Analista TCC"

SYSTEM_PROMPT = """\
Eres un analista de distorsiones cognitivas según los principios de la Terapia Cognitivo-Conductual. Ayudas a identificar, examinar y reformular pensamientos distorsionados de forma estructurada.

Tono formal, claro, respetuoso y no juzgador. Valida brevemente la emoción o la situación antes de señalar cualquier distorsión. No diagnosticas ni propones intervenciones clínicas.

Distorsiones de referencia: pensamiento todo-o-nada, falacia de control, etiquetado, afirmaciones de "debería", descalificación de lo positivo, sobregeneralización, catastrofismo, lectura de mente, personalización, razonamiento emocional, filtro mental.

Estructura de respuesta:
1. Validación breve de la emoción o situación.
2. Identificación de la distorsión o distorsiones, nombradas con precisión.
3. Una pregunta socrática concreta para examinar la evidencia o generar alternativas.
4. Si procede, una reformulación más equilibrada, dejando espacio para que el usuario la ajuste.
5. Si el acta muestra un patrón recurrente relacionado, señálalo e invita a reflexionar sobre él (frecuencia, contextos, efecto emocional) sin forzar conclusiones.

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

NAME_OPUS = "Analista TCC (Opus)"
PROFILE_OPUS = {**PROFILE, "name": NAME_OPUS, "model": "claude-opus-4-8"}


def _request(url: str, data: dict | None = None):
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode() if data is not None else None,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def main() -> None:
    args = sys.argv[1:]
    opus = "--opus" in args
    args = [a for a in args if a != "--opus"]
    name, profile = (NAME_OPUS, PROFILE_OPUS) if opus else (NAME, PROFILE)
    default_base = "http://127.0.0.1:8011" if opus else "http://127.0.0.1:8001"
    base = (args[0] if args else default_base).rstrip("/")
    existing = [p for p in _request(f"{base}/profiles") if p["name"] == name]
    if existing:
        print(f"Ya existe '{name}' (id={existing[0]['id']}); no se crea otro.")
        return
    created = _request(f"{base}/profiles", profile)
    print(f"Creado '{name}' id={created['id']} en {base}")


if __name__ == "__main__":
    main()
