"""Compara actas de reflexion sobre un trozo fijo (fase 1, H3.2; falsación de D19). Gasta API.

Uso: .venv/bin/python scripts/comparar_compresor.py [salida.json]

Pasa backend/tests/fixtures/reflexion_chunk.json por el prompt real del compresor
(_build_user_message y su system de reflexion), sin acta previa, con tres configuraciones:
Haiku a 0.2, Sonnet sin temperature (lo que hace hoy el código) y Sonnet a 0.2.
Llama a la API directamente para fijar la temperatura sin tocar compressor.py, y no escribe
en ninguna BD. Imprime cada acta con su uso y su coste.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import anthropic  # noqa: E402

from backend.config import settings  # noqa: E402
from backend.services.compressor import _ACTA_GEN_TOKENS, _MODES, _build_user_message  # noqa: E402
from backend.services.llm import compute_cost, usage_dict  # noqa: E402

CHUNK = json.loads((ROOT / "backend/tests/fixtures/reflexion_chunk.json").read_text())

CONFIGS = [
    ("haiku_t0.2", "claude-haiku-4-5-20251001", 0.2),
    ("sonnet_sin_temperature", "claude-sonnet-4-6", None),
    ("sonnet_t0.2", "claude-sonnet-4-6", 0.2),
]


def main() -> None:
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    user_msg = _build_user_message(None, CHUNK, "reflexion")
    system = _MODES["reflexion"][2]
    results = []
    total = 0
    for label, model, temperature in CONFIGS:
        kwargs = {
            "model": model,
            "max_tokens": _ACTA_GEN_TOKENS,
            "system": system,
            "messages": [{"role": "user", "content": user_msg}],
        }
        if temperature is not None:
            kwargs["temperature"] = temperature
        r = client.messages.create(**kwargs)
        usage = usage_dict(r.usage)
        cost = compute_cost(model, usage)
        total += cost
        results.append(
            {
                "config": label,
                "model": model,
                "temperature": temperature,
                "usage": usage,
                "cost_usd": str(cost),
                "acta": r.content[0].text,
            }
        )
        print(
            f"\n===== {label} ({model}, temperature={temperature}) — {cost} USD =====\n"
        )
        print(r.content[0].text)
    print(f"\nTotal: {total} USD")
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(results, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
