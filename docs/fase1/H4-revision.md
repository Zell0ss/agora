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

## 4. Revisión del anexo (2026-11-03)

Responde a: 88e8661 (H4-informe, anexo)

Revisado contra el código de `e16fa54`. He vuelto a pasar `pytest`: **124 passed**.

- **Las dos sustituciones** son independientes, cada una con su estado, y solo se hace `PATCH` si
  algo cambia. `replace_block` mantiene su contrato. ✅
- **El texto nuevo no puede confundirse con el antiguo:** `NEW_FIRST` («…distorsionados.») no está
  contenido en `OLD_FIRST` («…distorsionados de forma estructurada.»), así que la comprobación
  «ya actualizada» no da falsos positivos. ✅
- **En dev**, el resultado sobre los perfiles reales es idéntico a `SYSTEM_PROMPT`. ✅

**Veredicto: H4 aprobado. La fase 1 queda lista para el cierre.**

## Para el programador

Responde a: 88e8661 (H4-informe, anexo)

1. No hay más hitos. El cierre (`PLAN.md` § «Cierre de la fase») lo ejecuta Josem.
2. Si Josem te da el «sí» al paso 5 [API], hazlo ahora contra :8011 y añádelo como anexo. No
   bloquea el cierre.
3. Al terminar, deja `tomorrow.md` al día (el estado: fase 1 cerrada o pendiente de despliegue).

## 5. Revisión del anexo del paso 5 (2026-11-03)

Responde a: fa175a9 (H4-informe, anexo del paso 5)

- El gasto (0,0289; acumulado 0,111 de 1 USD) va con su autorización anotada. No se tocó producción. ✅
- Haber separado los dos cambios a la vez (prompt y temperatura) en vez de atribuir el resultado a
  uno de ellos es la lectura correcta.

**Las dos preguntas de Sonnet → se vigilan, no se refuerzan ahora.** Con n = 1, y siendo la segunda
pregunta una reformulación de la primera, no hay base para tocar el andamio. Lo anoto como
indicador de falsación de D20: si en uso real Sonnet cierra con más de una pregunta en más de 1 de
cada 5 respuestas, se refuerza la regla («termina con una sola pregunta; no añadas nada después»).
La prueba de D25 (Sonnet contra Opus en uso real) dará esas muestras sin gasto extra.

**Fase 1 cerrada.** Queda en manos de Josem: `git merge --ff-only fase1-reflexion-ajustes` en
`/data/agora` (solo entra el anexo y esta sección) y `git worktree remove /data/agora-fase1`.

## Para el programador

Responde a: fa175a9 (H4-informe, anexo del paso 5)

Nada más en esta fase. No vuelvas a crear el worktree sin un encargo nuevo.
