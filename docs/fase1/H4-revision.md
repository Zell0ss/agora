# H4 — Revisión

Responde a: 38bdbb9 (H4-informe)

Revisado contra el código de `0b35127`. He vuelto a pasar `pytest`: **121 passed**.

## 1. Comprobado

- **D23:** `_MODELS_NO_TEMPERATURE = {"claude-opus-4-8"}`, con D23 y H3.0 citados. `CLAUDE.md` y la
  docstring están corregidos. ✅
- **Plantilla del acta:** ya dice «Josem». ✅
- **D24:** el bloque nuevo es literal, el «Ejemplo de tono» está intacto, y `OLD_BLOCK`/`NEW_BLOCK`
  son explícitos. ✅
- **`--update`:** solo toca los dos perfiles del analista, es idempotente, respeta los prompts
  editados a mano, rechaza `--opus` y `--update` juntos y por defecto va a :8011. Comprobarlo en
  dev sin escribir nada fue un buen gesto. ✅

## 2. Decisiones que pedías

1. **Paso 5 [API]:** lo decide Josem en tu ventana. No bloquea el cierre.
2. **«de forma estructurada» → se cambia.** *Atribución: hueco del plan (arquitecto); D24 sustituía
   el bloque y no miró la primera línea.* La primera frase del prompt termina en «…reformular
   pensamientos distorsionados.», sin «de forma estructurada». `--update` sustituye también esa
   línea, con la misma regla: si no aparece literal, no la toca y lo dice. Las dos sustituciones son
   independientes, así que un perfil puede quedar con una hecha y la otra no, y el script dice
   cuál.

   ```python
   # backend/tests/test_seed_analista.py
   def test_prompt_sin_estructurada():
       assert "de forma estructurada" not in SYSTEM_PROMPT

   def test_update_sustituye_tambien_la_primera_linea(): ...   # prompt antiguo completo → ninguno de los dos textos antiguos queda
   ```
3. **Las temperaturas guardadas:** gracias por la tabla. Es la consecuencia que Josem eligió (D23).
   Se la paso para que confirme los valores antes del reinicio del cierre.

## 3. Veredicto

**Aprobado con un retoque** (§2.2).

## Para el programador

Responde a: 38bdbb9 (H4-informe)

1. Retoque H4.1: el §2.2, con sus dos pruebas.
2. Para con un anexo en `H4-informe.md` y la salida de `make test`.
3. Si Josem te da el «sí» al paso 5, hazlo **después** del retoque, para que pruebe el prompt
   definitivo.
