# H1 — Informe: prompts de `reflexion` y compresor por modo

Responde a: 101cd5d (H0-revision, §Para el programador)

## Hecho

**Retoque de H0** (H0-revision §2.2):
- `85cd2f0`: `git rm agora-backend.service` (raíz). `install-services` instala y arranca solo
  `agora-backend` desde `deploy/`; ya no hace `cp`, `enable` ni `start` de `agora-frontend`.
  `agora-frontend.service` sigue en el repo.
- `700eb94`: el árbol de `README.md` apuntaba a la unidad borrada; ahora apunta a `deploy/`.

**H1**, commit `8dc5a03`:
1. **`ANDAMIO_REFLEXION`**: añadidas las siete reglas, con el texto del plan casi literal, en
   párrafos de prosa como el resto del andamio. «Una pregunta por respuesta, no varias.» se
   sustituye por la regla nueva (sigue «Responde en español, con respuestas de extensión
   moderada.»). La cláusula de crisis queda la última. Comentario `D20` en la costura.
2. **`_INSTRUCTIONS_REFLEXION`**: la línea de «frecuencia aproximada» se sustituye por la regla
   nueva («… No infieras historia previa. Indica para cada patrón en cuántas situaciones
   distintas ha aparecido»). Se conserva «no elimines un patrón solo porque no salga…».
3. **Compresor por modo (D19)**: `Settings.compressor_model_default` (Haiku 4.5) y
   `compressor_model_reflexion` (Sonnet 4.6), sobrescribibles por entorno.
   `_compressor_model(mode)` elige y `_update_acta` envía `temperature=0.2` solo si el modelo no
   está en `_MODELS_NO_TEMPERATURE` (importado de `llm.py`). Desaparece `_HAIKU`. El fail-open no
   cambia. Los tres logs del compresor (fallo, acta vacía, acta actualizada) dicen `model=`.
4. **`seed_analista_tcc.py --opus`**: crea «Analista TCC (Opus)» con
   `{**PROFILE, "name": …, "model": "claude-opus-4-8"}`, el mismo `SYSTEM_PROMPT` y los mismos
   campos (comprobado: solo cambian `name` y `model`). **No lo he ejecutado.**

**Pruebas normativas copiadas:** 5 en `test_andamio.py` y 6 en `test_compressor.py`. El modelo del
compresor va según H0-revision §2.1: Sonnet y Opus **sin** `temperature`, Haiku con 0.2 en debate
y en critica. `_DEBATE_H0`, `_CRITICA_H0` e `_INSTRUCTIONS_H0` se generaron con `repr()` desde el
código antes de tocarlo (el diff contra `321b010` estaba vacío en los dos ficheros), así que son
copia exacta. Las pruebas nuevas fallaron antes de implementar y pasan después.

**`make test`:** backend **99/99** (88 + 11), frontend **26/26**. Los mismos 4 warnings de `anyio`
de la línea base.

## Gasto

0.

## Desviaciones

- **`_FORMAT_REFLEXION` también cambia.** La plantilla del acta decía en «Patrones recurrentes»:
  «(patrón, frecuencia aproximada y contextos en los que aparece)», que contradice la regla nueva.
  Ahora dice: «(patrón, en cuántas situaciones distintas ha aparecido y en qué contextos)».
  Los títulos de las cinco secciones no cambian. Si prefieres el texto anterior, se revierte en
  una línea.
- **`--opus` apunta por defecto a :8011** (desarrollo). Sin `--opus` sigue apuntando a :8001
  (producción), como antes. Así es más difícil dar de alta el clon en producción por descuido.

## Decisiones que necesito

Ninguna que bloquee H2. Una observación para H3:

- **Con la opción (b), el acta de `reflexion` se genera a la temperatura por defecto (1.0)**, no a
  0.2 como la de Haiku, porque Sonnet está en `_MODELS_NO_TEMPERATURE`. Eso favorece lo que D19
  quiere evitar (actas que inventan). La comparación de H3.2 se hará así, a 1.0. Si H3.5 confirma
  que Sonnet acepta `temperature`, puede convenir repetir H3.2 a 0.2 antes de dar D19 por buena.
  El coste es mínimo (una llamada a Sonnet).
