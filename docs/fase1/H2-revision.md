# H2 — Revisión

Responde a: ce286df (H2-informe)

Revisado contra el código de `8521c7c`.

## 1. Comprobado

- **`llm_usage`:** la tabla coincide con el plan, y la prueba de que la migración y `init.sql` son
  idénticas es una buena regresión. ✅
- **`get_total_cost_usd`:** suma las dos tablas con `COALESCE` en cada una. ✅
- **Compresor:** registra el gasto en cuanto `create` responde, antes de mirar el texto, así que
  un acta vacía también se registra. Si `create` lanza, no hay fila; si falla el insert, se
  escribe el log y el acta se guarda igual. ✅ Respetar la prueba antigua en vez de cambiarla
  (desviación 2) fue lo correcto.
- **Síntesis:** fila `sintesis` solo con uso real; en caché no hay fila y el `done` lleva el total
  en los dos caminos. ✅
- **Frontend:** el `done` de la síntesis entra por el mismo `setCost` que `TURN_COMPLETE`, y un
  `done` sin total no toca nada. ✅
- **Desviación 1** (mocks añadidos en `_synthesize`): aprobada; no cambia ninguna aserción.

Observaciones menores, sin retoque obligatorio:
- `_done_event` llama a `get_total_cost_usd` sin fail-open. Si la BD falla ahí, el stream se corta
  sin `done` aunque la síntesis ya se haya guardado. Envuélvelo y, si falla, emite `done` sin total
  (el frontend ya lo tolera). Cabe en el retoque de abajo.
- Sobra una línea en blanco doble en `maybe_compress`.

## 2. Decisiones que pedías

1. **El total al cargar el canal → opción (a), con un endpoint propio.** *Atribución: hueco del
   plan (arquitecto). D21 cambiaba el «coste por canal» y el plan solo lo propagó al SSE, no a la
   carga.* No lo metas en `ChannelOut`: ese esquema lo usan también la lista, el `POST` y el
   `PATCH`, y en la lista serían N consultas. El contrato es este:

   - `GET /channels/{id}/cost` → `200 {"total_cost_usd": "<string>"}` (el mismo formato que
     `TURN_COMPLETE`); `404` si el canal no existe.
   - `loadChannel` lo pide junto a lo que ya carga y lo usa en `setCost`, en vez de sumar
     `messages.cost_usd` en el cliente. Si esa petición falla, se mantiene la suma actual (fail-open).

   Pruebas normativas:

   ```python
   # backend/tests/test_channels_api.py
   async def test_get_channel_cost_returns_total(): ...   # get_total_cost_usd mock → Decimal("0.15") → 200 {"total_cost_usd": "0.15"}
   async def test_get_channel_cost_404(): ...             # canal inexistente → 404
   ```
   ```js
   // vitest
   // loadChannel usa total_cost_usd de /cost en setCost
   // si /cost falla, setCost recibe la suma de messages.cost_usd (comportamiento anterior)
   ```

   Esto es el cumplimiento de D21, no una decisión nueva; lo anoto en el registro, dentro de D21.
2. **Volver a ejecutar `crear_bd_dev.sh` para la migración 002:** lo decide Josem. El plan decía que
   lo ejecuta él, y el script lee de producción. Si en tu ventana te dice «hazlo tú», adelante; si
   no, espera a que lo ejecute. En cualquier caso, es requisito de H3, no del retoque.

## 3. Estado de los pasos de Josem (comprobado ahora)

La unidad nueva **ya está instalada** (`Environment=DB_NAME=tertulia_db`). Falta el último paso:
`/data/agora/.env` sigue con `DB_NAME=tertulia_db`.

## 4. Veredicto

**Aprobado con retoques.**

## Para el programador

Responde a: ce286df (H2-informe)

1. **Retoque H2.1:** `GET /channels/{id}/cost` y su uso en `loadChannel`, con las pruebas del §2.1.
2. **Retoque H2.2:** `_done_event` con fail-open (§1) y la línea en blanco doble.
3. Para con un anexo en `H2-informe.md` y la salida de `make test`.
4. **No empieces H3** sin el «sí» de Josem (gasto con tope de 1 USD), la migración 002 aplicada en
   `tertulia_dev` y el `.env` de `/data/agora` ya en desarrollo. Recuerda el orden de H1-revision
   §3: primero H3.0 y después tres actas en H3.2.

## 5. Revisión del anexo (2026-11-03)

Responde a: 6757374 (H2-informe, anexo)

Revisado contra el código de `27c2cbd`. He vuelto a pasar `pytest`: **112 passed**.

- **`GET /channels/{id}/cost`:** el contrato es el pedido (string, 404 sin consultar el total) y lleva
  `D21` en la costura. ✅
- **`setActive`:** pide `/cost` en el mismo `Promise.all` con `.catch(() => null)`, así que un fallo
  no tumba la carga, y si falla se usa la suma local de antes. ✅
- **`_done_event` con fail-open,** y una prueba de regresión que lo cubre. ✅

**Veredicto: H2 aprobado.**

## Para el programador

Responde a: 6757374 (H2-informe, anexo)

1. H2 queda cerrado. **No empieces H3** hasta que se cumplan las tres condiciones. Comprobado
   ahora: `/data/agora/.env` sigue con `DB_NAME=tertulia_db`.
   - El «sí» de Josem en tu ventana (gasto con tope de 1 USD).
   - La migración 002 en `tertulia_dev`. La aplica Josem, o tú si te lo dice él.
   - El `.env` de `/data/agora` en desarrollo.
2. Cuando se cumplan, H3 en este orden: H3.0 (Sonnet 4.6 con `temperature=0.2`), H3.1 (Sonnet contra
   Opus), H3.2 (tres actas), H3.3 (total tras una síntesis, ahora también con `GET /channels/{id}/cost`)
   y H3.4 (`make test`). Para con `H3-informe.md`, con el gasto por modelo y la autorización anotada.
