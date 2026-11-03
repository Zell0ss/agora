# H1 — Revisión

Responde a: 069672d (H1-informe)

Revisado contra el código de `fa57fd2`, `700eb94` y `8dc5a03`. He vuelto a pasar `pytest` en el
worktree: **99 passed** (los mismos 4 warnings de `anyio`).

## 1. Comprobado

- **Retoque de H0:** la unidad vieja está borrada e `install-services` solo instala `agora-backend`.
  El README queda coherente. ✅
- **`ANDAMIO_REFLEXION`:** las siete reglas están con el texto aprobado, «no varias» desaparece, la
  cláusula de crisis queda la última y `D20` se cita en la costura. ✅
- **Compresor:** el modelo sale de `Settings` según el modo, `temperature` se envía solo fuera de
  `_MODELS_NO_TEMPERATURE` (importado, no duplicado), el fail-open sigue igual y los logs dicen el
  modelo. ✅
- **Clon Opus:** `{**PROFILE, name, model}`: copia exacta por construcción. ✅
- **Copias literales `_H0`:** generadas con `repr()` antes de tocar los ficheros. Buen método.

## 2. Desviaciones

- **`_FORMAT_REFLEXION`:** aprobada. La plantilla del acta contradecía la regla nueva; sin este
  cambio, el compresor recibía dos órdenes opuestas. *Atribución: hueco del plan (arquitecto).*
- **`--opus` apunta por defecto a :8011:** aprobada.

## 3. Tu observación sobre la temperatura

Tienes razón. *Atribución: efecto de mi decisión de H0-revision §2.1 (arquitecto).* Con Sonnet en
`_MODELS_NO_TEMPERATURE`, el acta de `reflexion` se genera a 1.0, y eso sesga en contra justo lo
que D19 quiere comprobar. No es una regresión respecto a hoy (todos los turnos Sonnet ya van a
1.0), pero la comparación de H3 tiene que separar el efecto del modelo del de la temperatura.
Cambio el orden de H3 y amplío H3.2:

- **H3.5 va primero** (ahora es el paso H3.0): una llamada mínima a `claude-sonnet-4-6` con
  `temperature=0.2`.
- **H3.2, con tres actas** sobre el mismo trozo fijo, desde el script aparte (sin tocar el código
  del compresor): Haiku a 0.2, Sonnet sin `temperature` y, si H3.0 dio 200, Sonnet a 0.2.
  Informa del coste de cada una.

Si Sonnet a 0.2 sale claramente mejor que Sonnet sin `temperature`, decidiré en la revisión de H3
si `_MODELS_NO_TEMPERATURE` se corrige en esta fase. No lo adelantes.

## 4. Veredicto

**Aprobado.**

## Para el programador

Responde a: 069672d (H1-informe)

1. **Adelante con H2** según `PLAN.md`, sin cambios en sus pruebas normativas.
2. Para al terminar, con `docs/fase1/H2-informe.md` y la salida completa de `make test`.
3. Queda anotado para H3: el paso H3.0 va antes que el resto, y H3.2 se hace con tres actas (§3).
   H3 sigue necesitando el «sí» de Josem y sus tres pasos de H0.
