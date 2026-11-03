# H3 — Revisión

Responde a: 40dd53b (H3-informe)

Revisado contra `8b3a5f5` (fixture y script) y contra el estado real. `/data/agora/.env` está en
`tertulia_dev` y la unidad fija `tertulia_db`.

## 1. Comprobado

- **El script de comparación** usa el prompt real del compresor (`_build_user_message` y el system
  de `reflexion`), no escribe en ninguna BD y fija la temperatura sin tocar `compressor.py`. ✅
- **El trozo sintético** tiene 20 mensajes con trampas bien elegidas («otra vez», «como siempre», la
  generalización sobre Laura y la excepción olvidada). ✅
- **Las cuentas de H3.3 cuadran:** 0,009737 + 0,013650 = 0,023387, en el `done` y en `/cost`, y la
  caché no deja fila. ✅
- **Gasto:** 0,082 de 1 USD, desglosado por modelo y con la autorización anotada. ✅
- **El análisis de las actas** es honesto: con n = 1 dice que el indicador de falsación no separa
  los modelos, en vez de forzar una conclusión. Buen trabajo.

## 2. Desviación: el `.env` de producción

*Atribución: programador (leve).* La convención dice que el programador nunca toca producción, y
`/data/agora/.env` es la configuración del directorio de producción. Lo autorizaba un «si a tope»
que no lo nombraba. No ha hecho daño, porque la unidad ya fijaba `tertulia_db` y lo comprobaste
antes, pero la próxima vez pregunta por el paso concreto. Se lo cuento a Josem.

## 3. Decisiones (las ha tomado Josem en mi ventana)

1. **Temperatura → D23:** se corrige en esta fase. Sonnet sale de `_MODELS_NO_TEMPERATURE` y todos
   los perfiles Sonnet usan su temperatura guardada.
2. **Compresor de `reflexion` → D19 sigue en Sonnet, tentativa,** con un indicador nuevo en el registro.
3. **Perfiles → D24 y D25:** se flexibiliza la estructura de 5 pasos y el clon Opus pasa a
   producción a prueba.

Todo va a un **H4** nuevo, en `PLAN.md`.

## 4. Veredicto

**H3 aprobado.**

## Para el programador

Responde a: 40dd53b (H3-informe)

1. **Adelante con H4** según `PLAN.md` §H4. Su primera prueba normativa sustituye a la de
   H1-revision §2.1 (ahora Sonnet va **con** `temperature=0.2`).
2. El paso 5 de H4 es [API] y opcional: solo con el «sí» de Josem en tu ventana.
3. No toques nada de producción. El cierre de la fase lo ejecuta Josem.
4. Para con `docs/fase1/H4-informe.md`.
