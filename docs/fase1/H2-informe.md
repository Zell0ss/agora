# H2 — Informe: el gasto de compresión y síntesis suma al canal

Responde a: f010146 (H1-revision, §Para el programador)

## Hecho

Commit `8521c7c`.

1. **Migración `002_llm_usage.sql`** con la tabla tal cual el plan, y la misma tabla en `init.sql`.
   Una prueba de regresión comprueba que las dos definiciones son idénticas.
2. **Queries** (`backend/db/queries/messages.py`): `insert_llm_usage(channel_id, kind, model,
   tokens_in, tokens_out, cost_usd)`. `get_total_cost_usd` hace dos consultas en el mismo cursor
   (`messages` y `llm_usage`, cada una con `COALESCE(SUM(cost_usd), 0)`) y las suma en Python. Elegí
   dos para que la prueba con cursor simulado compruebe la suma de verdad.
3. **Compresor:** `_update_acta(..., channel_id=None)` registra la fila `compresion` justo después
   de que `create` responda y antes de mirar el texto, así que un acta vacía también queda
   registrada. `cost_usd = compute_cost(model, usage)` y `tokens_in` incluye la caché (como en
   `messages`). Si `create` lanza excepción, no hay fila. Si falla el insert, se escribe un
   `logger.error` y el acta se guarda igual. Sin `channel_id` no registra nada, y eso lo usará el
   script de comparación de H3.2.
4. **Síntesis:** guarda el dict de uso que devuelve `stream_turn` (antes se descartaba) y, al
   terminar con éxito, inserta la fila `sintesis` con su `cost_usd`. Es fail-open, como el
   compresor. El evento `done` lleva siempre `total_cost_usd` como string, también cuando se sirve
   la caché, y en ese caso sin fila.
5. **Frontend:** `dispatchSynthesisEvent` en `services/sse.js`. `SynthesisModal` lo usa, y el `done`
   llama a `useThreadStore.setCost(total)`, la misma acción que usa `TURN_COMPLETE` desde
   `Composer`. Un `done` sin total (backend antiguo) no toca el total. `vite build` compila; la
   salida fue al scratchpad, sin tocar el `dist/` de producción.

**Pruebas normativas copiadas:** `test_init_sql_tiene_llm_usage`, las 4 del compresor, las 2 de
la síntesis, `test_total_suma_mensajes_y_utilidad` y la de vitest («el store actualiza el total al
procesar un `done` de síntesis»).

**Regresión añadidas:** `test_migracion_002_coincide_con_init_sql`, `test_insert_llm_usage_inserta_la_fila`
y «un `done` sin total no toca el total» (vitest).

**`make test`:** backend **109/109** (99 + 10), frontend **28/28** (26 + 2). Salida completa al
final.

## Gasto

0.

## Desviaciones

- **Pruebas antiguas de síntesis:** el helper `_synthesize` de `test_synthesizer.py` (anterior a la
  fase) ahora también simula `insert_llm_usage` y `get_total_cost_usd`. Sin eso iría a la BD real
  y fallaría. No cambia ninguna aserción.
- **`_update_acta` sigue devolviendo el texto** y registra el gasto dentro. La primera versión
  devolvía la respuesta del SDK, pero rompía `test_maybe_compress_compresses_when_at_threshold`
  (anterior a la fase), que simula `_update_acta` devolviendo un `str`. No he cambiado esa
  prueba: he cambiado el diseño para respetarla.

## Decisiones que necesito

1. **El total se pierde al recargar el canal.** *Hueco del plan, toca un contrato.* Al abrir un
   canal, el frontend calcula el total sumando solo `messages.cost_usd` (`useChannelStore.js:48`),
   y `GET /channels/{id}` no devuelve ningún total. El gasto de utilidad se ve tras un turno o una
   síntesis (eso lo cubre H2), pero al cambiar de canal o recargar vuelve a la suma sin
   fontanería. El paso H3.3 del plan habla de comprobarlo «en `GET` del canal», y hoy esa
   respuesta no lleva el total. Opciones:
   - (a) `GET /channels/{id}` (o `/messages`) devuelve `total_cost_usd` desde
     `get_total_cost_usd`, y `loadChannel` lo usa en vez de sumar. Es un campo nuevo en la API,
     una prueba en el backend y otra en el frontend.
   - (b) Dejarlo así en esta fase: el total completo solo aparece tras el primer turno o la primera
     síntesis.

   Recomiendo (a): es pequeño, y sin él el contador vuelve a no ver la fontanería, que es justo lo
   que D21 quiere corregir.
2. **Antes de H3, `tertulia_dev` necesita la migración 002.** Basta con volver a ejecutar
   `scripts/crear_bd_dev.sh` (idempotente). ¿Lo ejecuto yo desde el worktree (solo escribe en
   `tertulia_dev` y lee `profiles` de producción), o lo ejecuta Josem como en H0?

## Salida de `make test`

```
/data/agora/.venv/bin/python -m pytest backend/tests/ -v
============================= test session starts ==============================
platform linux -- Python 3.11.0rc1, pytest-9.0.3, pluggy-1.6.0 -- /data/agora/.venv/bin/python
cachedir: .pytest_cache
rootdir: /data/agora-fase1
configfile: pyproject.toml
plugins: anyio-4.13.0, asyncio-1.4.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 109 items

backend/tests/test_andamio.py::test_tertuliano_debate_includes_andamio PASSED [  0%]
backend/tests/test_andamio.py::test_facilitador_no_andamio PASSED        [  1%]
backend/tests/test_andamio.py::test_tertuliano_critica_includes_andamio_critica PASSED [  2%]
backend/tests/test_andamio.py::test_transcript_labels_human_as_josem PASSED [  3%]
backend/tests/test_andamio.py::test_transcript_labels_persona_by_name PASSED [  4%]
backend/tests/test_andamio.py::test_transcript_skips_system_role PASSED  [  5%]
backend/tests/test_andamio.py::test_summary_prepended_to_transcript PASSED [  6%]
backend/tests/test_andamio.py::test_empty_messages_returns_placeholder_block PASSED [  7%]
backend/tests/test_andamio.py::test_tertuliano_reflexion_uses_andamio_reflexion PASSED [  8%]
backend/tests/test_andamio.py::test_reflexion_does_not_use_other_andamios PASSED [  9%]
backend/tests/test_andamio.py::test_andamio_reflexion_contains_crisis_clause PASSED [ 10%]
backend/tests/test_andamio.py::test_facilitador_reflexion_no_andamio PASSED [ 11%]
backend/tests/test_andamio.py::test_debate_and_critica_system_unchanged PASSED [ 11%]
backend/tests/test_andamio.py::test_reflexion_no_afirma_historial PASSED [ 12%]
backend/tests/test_andamio.py::test_reflexion_una_sola_pregunta PASSED   [ 13%]
backend/tests/test_andamio.py::test_reflexion_reglas_nuevas PASSED       [ 14%]
backend/tests/test_andamio.py::test_reflexion_crisis_sigue_al_final PASSED [ 15%]
backend/tests/test_andamio.py::test_debate_y_critica_no_cambian PASSED   [ 16%]
backend/tests/test_channels_api.py::test_create_channel PASSED           [ 17%]
backend/tests/test_channels_api.py::test_list_channels PASSED            [ 18%]
backend/tests/test_channels_api.py::test_get_channel PASSED              [ 19%]
backend/tests/test_channels_api.py::test_get_channel_not_found PASSED    [ 20%]
backend/tests/test_channels_api.py::test_patch_channel PASSED            [ 21%]
backend/tests/test_channels_api.py::test_list_roster PASSED              [ 22%]
backend/tests/test_channels_api.py::test_add_to_roster PASSED            [ 22%]
backend/tests/test_channels_api.py::test_add_to_roster_limit_exceeded PASSED [ 23%]
backend/tests/test_channels_api.py::test_remove_from_roster PASSED       [ 24%]
backend/tests/test_channels_api.py::test_remove_from_roster_not_found PASSED [ 25%]
backend/tests/test_channels_api.py::test_patch_roster_entry PASSED       [ 26%]
backend/tests/test_channels_api.py::test_list_channel_messages_returns_history PASSED [ 27%]
backend/tests/test_channels_api.py::test_list_channel_messages_404_unknown_channel PASSED [ 28%]
backend/tests/test_channels_api.py::test_create_reflexion_channel PASSED [ 29%]
backend/tests/test_channels_api.py::test_create_channel_unknown_mode_rejected PASSED [ 30%]
backend/tests/test_channels_api.py::test_add_tertuliano_to_empty_reflexion_roster PASSED [ 31%]
backend/tests/test_channels_api.py::test_add_facilitador_to_reflexion_rejected PASSED [ 32%]
backend/tests/test_channels_api.py::test_add_second_profile_to_reflexion_rejected PASSED [ 33%]
backend/tests/test_channels_api.py::test_reactivating_second_profile_in_reflexion_rejected PASSED [ 33%]
backend/tests/test_channels_api.py::test_debate_roster_rules_unchanged PASSED [ 34%]
backend/tests/test_channels_api.py::test_patch_mode_to_reflexion_with_one_tertuliano_ok PASSED [ 35%]
backend/tests/test_channels_api.py::test_patch_mode_to_reflexion_with_invalid_roster_rejected[tipos0] PASSED [ 36%]
backend/tests/test_channels_api.py::test_patch_mode_to_reflexion_with_invalid_roster_rejected[tipos1] PASSED [ 37%]
backend/tests/test_channels_api.py::test_patch_mode_to_reflexion_with_invalid_roster_rejected[tipos2] PASSED [ 38%]
backend/tests/test_channels_api.py::test_patch_reactivate_blocked_at_roster_cap PASSED [ 39%]
backend/tests/test_channels_api.py::test_patch_reactivate_allowed_below_cap PASSED [ 40%]
backend/tests/test_channels_api.py::test_patch_active_on_already_active_entry_at_cap_ok PASSED [ 41%]
backend/tests/test_compressor.py::test_maybe_compress_skips_when_below_threshold PASSED [ 42%]
backend/tests/test_compressor.py::test_maybe_compress_compresses_when_at_threshold PASSED [ 43%]
backend/tests/test_compressor.py::test_maybe_compress_uses_summary_after_id PASSED [ 44%]
backend/tests/test_compressor.py::test_reflexion_prompt_has_the_five_sections PASSED [ 44%]
backend/tests/test_compressor.py::test_reflexion_prompt_drops_debate_only_rules PASSED [ 45%]
backend/tests/test_compressor.py::test_reflexion_prompt_keeps_previous_acta_and_patterns PASSED [ 46%]
backend/tests/test_compressor.py::test_debate_and_critica_formats_intact PASSED [ 47%]
backend/tests/test_compressor.py::test_reflexion_compress_sends_reflexion_prompt_and_stores_acta PASSED [ 48%]
backend/tests/test_compressor.py::test_reflexion_compress_fails_open PASSED [ 49%]
backend/tests/test_compressor.py::test_instrucciones_reflexion_no_infieren PASSED [ 50%]
backend/tests/test_compressor.py::test_instrucciones_debate_no_cambian PASSED [ 51%]
backend/tests/test_compressor.py::test_modelo_reflexion_es_sonnet_por_defecto PASSED [ 52%]
backend/tests/test_compressor.py::test_modelo_debate_y_critica_es_haiku PASSED [ 53%]
backend/tests/test_compressor.py::test_modelo_reflexion_configurable PASSED [ 54%]
backend/tests/test_compressor.py::test_fail_open_sigue PASSED            [ 55%]
backend/tests/test_compressor.py::test_compresion_registra_gasto PASSED  [ 55%]
backend/tests/test_compressor.py::test_acta_vacia_registra_gasto PASSED  [ 56%]
backend/tests/test_compressor.py::test_excepcion_no_registra_gasto PASSED [ 57%]
backend/tests/test_compressor.py::test_fallo_al_registrar_no_rompe PASSED [ 58%]
backend/tests/test_config.py::test_env_var_wins_over_dotenv PASSED       [ 59%]
backend/tests/test_llm.py::test_stream_turn_yields_tokens_then_usage PASSED [ 60%]
backend/tests/test_llm.py::test_stream_turn_cost_zero_for_unknown_model PASSED [ 61%]
backend/tests/test_llm.py::test_opus_4_8_price PASSED                    [ 62%]
backend/tests/test_llm.py::test_haiku_4_5_price PASSED                   [ 63%]
backend/tests/test_llm.py::test_cache_multipliers PASSED                 [ 64%]
backend/tests/test_orchestrator.py::test_run_turn_yields_sse_start_tokens_done PASSED [ 65%]
backend/tests/test_orchestrator.py::test_run_turn_saves_human_message_first PASSED [ 66%]
backend/tests/test_orchestrator.py::test_run_turn_empty_roster_yields_only_turn_complete PASSED [ 66%]
backend/tests/test_orchestrator.py::test_parse_mention_exact_match PASSED [ 67%]
backend/tests/test_orchestrator.py::test_parse_mention_accent_insensitive PASSED [ 68%]
backend/tests/test_orchestrator.py::test_parse_mention_case_insensitive PASSED [ 69%]
backend/tests/test_orchestrator.py::test_parse_mention_no_match_returns_none PASSED [ 70%]
backend/tests/test_orchestrator.py::test_parse_mention_no_at_symbol PASSED [ 71%]
backend/tests/test_orchestrator.py::test_run_turn_save_human_false_skips_human_insert PASSED [ 72%]
backend/tests/test_orchestrator.py::test_run_turn_mention_filters_to_one_speaker PASSED [ 73%]
backend/tests/test_orchestrator.py::test_reflexion_turn_yields_exactly_one_persona_reply_with_reflexion_andamio PASSED [ 74%]
backend/tests/test_orchestrator.py::test_reflexion_mention_with_single_profile_still_one_reply PASSED [ 75%]
backend/tests/test_orchestrator.py::test_reflexion_unknown_mention_still_one_reply PASSED [ 76%]
backend/tests/test_orchestrator.py::test_reflexion_otra_ronda_one_reply_and_no_new_human_message PASSED [ 77%]
backend/tests/test_orchestrator.py::test_reflexion_turn_with_two_active_profiles_errors_without_calling_llm PASSED [ 77%]
backend/tests/test_profiles_api.py::test_create_profile PASSED           [ 78%]
backend/tests/test_profiles_api.py::test_list_profiles PASSED            [ 79%]
backend/tests/test_profiles_api.py::test_get_profile PASSED              [ 80%]
backend/tests/test_profiles_api.py::test_get_profile_not_found PASSED    [ 81%]
backend/tests/test_profiles_api.py::test_patch_profile PASSED            [ 82%]
backend/tests/test_profiles_api.py::test_patch_profile_not_found PASSED  [ 83%]
backend/tests/test_profiles_api.py::test_delete_profile PASSED           [ 84%]
backend/tests/test_profiles_api.py::test_delete_profile_not_found PASSED [ 85%]
backend/tests/test_queries.py::test_total_suma_mensajes_y_utilidad PASSED [ 86%]
backend/tests/test_queries.py::test_insert_llm_usage_inserta_la_fila PASSED [ 87%]
backend/tests/test_schema.py::test_init_sql_channel_mode_enum_includes_all_modes PASSED [ 88%]
backend/tests/test_schema.py::test_init_sql_tiene_llm_usage PASSED       [ 88%]
backend/tests/test_schema.py::test_migracion_002_coincide_con_init_sql PASSED [ 89%]
backend/tests/test_stream.py::test_post_message_streams_sse PASSED       [ 90%]
backend/tests/test_stream.py::test_post_message_404_unknown_channel PASSED [ 91%]
backend/tests/test_stream.py::test_post_round_streams_sse PASSED         [ 92%]
backend/tests/test_stream.py::test_post_round_404_unknown_channel PASSED [ 93%]
backend/tests/test_stream.py::test_post_round_400_no_human_messages PASSED [ 94%]
backend/tests/test_synthesizer.py::test_reflexion_synthesis_uses_patterns_template PASSED [ 95%]
backend/tests/test_synthesizer.py::test_reflexion_synthesis_asks_for_plain_markdown_without_code_fence PASSED [ 96%]
backend/tests/test_synthesizer.py::test_other_modes_keep_the_original_template[debate] PASSED [ 97%]
backend/tests/test_synthesizer.py::test_other_modes_keep_the_original_template[critica] PASSED [ 98%]
backend/tests/test_synthesizer.py::test_sintesis_registra_gasto_y_devuelve_total PASSED [ 99%]
backend/tests/test_synthesizer.py::test_sintesis_cacheada_no_registra PASSED [100%]

=============================== warnings summary ===============================
backend/tests/test_stream.py::test_post_message_streams_sse
backend/tests/test_stream.py::test_post_round_streams_sse
  /data/agora/.venv/lib/python3.11/site-packages/anyio/_backends/_asyncio.py:605: DeprecationWarning: Passing 'msg' argument to Task.cancel() is deprecated since Python 3.11, and scheduled for removal in Python 3.14.
    should_retry = scope._deliver_cancellation(origin) or should_retry

backend/tests/test_stream.py::test_post_message_streams_sse
backend/tests/test_stream.py::test_post_round_streams_sse
  /data/agora/.venv/lib/python3.11/site-packages/anyio/_backends/_asyncio.py:605: DeprecationWarning: Passing 'msg' argument to Future.cancel() is deprecated since Python 3.11, and scheduled for removal in Python 3.14.
    should_retry = scope._deliver_cancellation(origin) or should_retry

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================= 109 passed, 4 warnings in 1.26s ========================
cd frontend && npx vitest run

 RUN  v4.1.8 /data/agora-fase1/frontend


 Test Files  7 passed (7)
      Tests  28 passed (28)
   Start at  22:45:48
   Duration  4.31s (transform 289ms, setup 580ms, import 963ms, tests 1.23s, environment 7.45s)

```

---

## Anexo — retoques de H2-revision (2026-11-03)

Responde a: d5116cb (H2-revision, §Para el programador)

### Hecho

Commit `27c2cbd`.

1. **H2.1 `GET /channels/{id}/cost`** → `200 {"total_cost_usd": "<string>"}` (`str()` del
   `Decimal`, igual que `TURN_COMPLETE`), `404` si el canal no existe, y en ese caso no consulta el
   total. Comentario `D21` en el endpoint, con el porqué de no meterlo en `ChannelOut`.
   **Frontend:** `getChannelCost` en `api.js`. `setActive` (la función de carga del canal en
   `useChannelStore`, la que la revisión llama `loadChannel`) lo pide en el mismo `Promise.all`,
   con `.catch(() => null)` para que un fallo no tumbe la carga, y usa `total_cost_usd` en
   `setCost`. Si falla, usa la suma local de antes, con el mismo formato que antes.
2. **H2.2** `_done_event` con fail-open: si `get_total_cost_usd` lanza, escribe `logger.error` y
   emite `done` sin total. Quitada la línea en blanco doble de `maybe_compress`.

**Pruebas normativas copiadas:** `test_get_channel_cost_returns_total`,
`test_get_channel_cost_404` y las dos de vitest (`store/useChannelStore.test.js`: usa el total de
`/cost`, y si falla usa la suma de `messages.cost_usd`). La de respaldo ya pasaba antes del
cambio, porque describe lo que el código hacía hasta ahora; la otra falló hasta implementar.
**Regresión:** `test_done_sin_total_si_falla_la_bd`: la síntesis se guarda y el último evento es
`{"type": "done"}`.

**`make test`:** backend **112/112** (109 + 3), frontend **30/30** (28 + 2). `vite build` compila
(salida al scratchpad).

### Gasto

0.

### Desviaciones

Ninguna.

### Decisiones que necesito

Ninguna. H3 sigue esperando lo que dice la revisión: el «sí» de Josem (tope de 1 USD), la
migración 002 en `tertulia_dev` y el `.env` de `/data/agora` en desarrollo.

### Salida de `make test`

```
/data/agora/.venv/bin/python -m pytest backend/tests/ -v
============================= test session starts ==============================
platform linux -- Python 3.11.0rc1, pytest-9.0.3, pluggy-1.6.0 -- /data/agora/.venv/bin/python
cachedir: .pytest_cache
rootdir: /data/agora-fase1
configfile: pyproject.toml
plugins: anyio-4.13.0, asyncio-1.4.0
asyncio: mode=Mode.AUTO, debug=False, asyncio_default_fixture_loop_scope=function, asyncio_default_test_loop_scope=function
collecting ... collected 112 items

backend/tests/test_andamio.py::test_tertuliano_debate_includes_andamio PASSED [  0%]
backend/tests/test_andamio.py::test_facilitador_no_andamio PASSED        [  1%]
backend/tests/test_andamio.py::test_tertuliano_critica_includes_andamio_critica PASSED [  2%]
backend/tests/test_andamio.py::test_transcript_labels_human_as_josem PASSED [  3%]
backend/tests/test_andamio.py::test_transcript_labels_persona_by_name PASSED [  4%]
backend/tests/test_andamio.py::test_transcript_skips_system_role PASSED  [  5%]
backend/tests/test_andamio.py::test_summary_prepended_to_transcript PASSED [  6%]
backend/tests/test_andamio.py::test_empty_messages_returns_placeholder_block PASSED [  7%]
backend/tests/test_andamio.py::test_tertuliano_reflexion_uses_andamio_reflexion PASSED [  8%]
backend/tests/test_andamio.py::test_reflexion_does_not_use_other_andamios PASSED [  8%]
backend/tests/test_andamio.py::test_andamio_reflexion_contains_crisis_clause PASSED [  9%]
backend/tests/test_andamio.py::test_facilitador_reflexion_no_andamio PASSED [ 10%]
backend/tests/test_andamio.py::test_debate_and_critica_system_unchanged PASSED [ 11%]
backend/tests/test_andamio.py::test_reflexion_no_afirma_historial PASSED [ 12%]
backend/tests/test_andamio.py::test_reflexion_una_sola_pregunta PASSED   [ 13%]
backend/tests/test_andamio.py::test_reflexion_reglas_nuevas PASSED       [ 14%]
backend/tests/test_andamio.py::test_reflexion_crisis_sigue_al_final PASSED [ 15%]
backend/tests/test_andamio.py::test_debate_y_critica_no_cambian PASSED   [ 16%]
backend/tests/test_channels_api.py::test_create_channel PASSED           [ 16%]
backend/tests/test_channels_api.py::test_list_channels PASSED            [ 17%]
backend/tests/test_channels_api.py::test_get_channel PASSED              [ 18%]
backend/tests/test_channels_api.py::test_get_channel_not_found PASSED    [ 19%]
backend/tests/test_channels_api.py::test_patch_channel PASSED            [ 20%]
backend/tests/test_channels_api.py::test_list_roster PASSED              [ 21%]
backend/tests/test_channels_api.py::test_add_to_roster PASSED            [ 22%]
backend/tests/test_channels_api.py::test_add_to_roster_limit_exceeded PASSED [ 23%]
backend/tests/test_channels_api.py::test_remove_from_roster PASSED       [ 24%]
backend/tests/test_channels_api.py::test_remove_from_roster_not_found PASSED [ 25%]
backend/tests/test_channels_api.py::test_patch_roster_entry PASSED       [ 25%]
backend/tests/test_channels_api.py::test_list_channel_messages_returns_history PASSED [ 26%]
backend/tests/test_channels_api.py::test_list_channel_messages_404_unknown_channel PASSED [ 27%]
backend/tests/test_channels_api.py::test_create_reflexion_channel PASSED [ 28%]
backend/tests/test_channels_api.py::test_create_channel_unknown_mode_rejected PASSED [ 29%]
backend/tests/test_channels_api.py::test_add_tertuliano_to_empty_reflexion_roster PASSED [ 30%]
backend/tests/test_channels_api.py::test_add_facilitador_to_reflexion_rejected PASSED [ 31%]
backend/tests/test_channels_api.py::test_add_second_profile_to_reflexion_rejected PASSED [ 32%]
backend/tests/test_channels_api.py::test_reactivating_second_profile_in_reflexion_rejected PASSED [ 33%]
backend/tests/test_channels_api.py::test_debate_roster_rules_unchanged PASSED [ 33%]
backend/tests/test_channels_api.py::test_patch_mode_to_reflexion_with_one_tertuliano_ok PASSED [ 34%]
backend/tests/test_channels_api.py::test_patch_mode_to_reflexion_with_invalid_roster_rejected[tipos0] PASSED [ 35%]
backend/tests/test_channels_api.py::test_patch_mode_to_reflexion_with_invalid_roster_rejected[tipos1] PASSED [ 36%]
backend/tests/test_channels_api.py::test_patch_mode_to_reflexion_with_invalid_roster_rejected[tipos2] PASSED [ 37%]
backend/tests/test_channels_api.py::test_patch_reactivate_blocked_at_roster_cap PASSED [ 38%]
backend/tests/test_channels_api.py::test_patch_reactivate_allowed_below_cap PASSED [ 39%]
backend/tests/test_channels_api.py::test_patch_active_on_already_active_entry_at_cap_ok PASSED [ 40%]
backend/tests/test_channels_api.py::test_get_channel_cost_returns_total PASSED [ 41%]
backend/tests/test_channels_api.py::test_get_channel_cost_404 PASSED     [ 41%]
backend/tests/test_compressor.py::test_maybe_compress_skips_when_below_threshold PASSED [ 42%]
backend/tests/test_compressor.py::test_maybe_compress_compresses_when_at_threshold PASSED [ 43%]
backend/tests/test_compressor.py::test_maybe_compress_uses_summary_after_id PASSED [ 44%]
backend/tests/test_compressor.py::test_reflexion_prompt_has_the_five_sections PASSED [ 45%]
backend/tests/test_compressor.py::test_reflexion_prompt_drops_debate_only_rules PASSED [ 46%]
backend/tests/test_compressor.py::test_reflexion_prompt_keeps_previous_acta_and_patterns PASSED [ 47%]
backend/tests/test_compressor.py::test_debate_and_critica_formats_intact PASSED [ 48%]
backend/tests/test_compressor.py::test_reflexion_compress_sends_reflexion_prompt_and_stores_acta PASSED [ 49%]
backend/tests/test_compressor.py::test_reflexion_compress_fails_open PASSED [ 50%]
backend/tests/test_compressor.py::test_instrucciones_reflexion_no_infieren PASSED [ 50%]
backend/tests/test_compressor.py::test_instrucciones_debate_no_cambian PASSED [ 51%]
backend/tests/test_compressor.py::test_modelo_reflexion_es_sonnet_por_defecto PASSED [ 52%]
backend/tests/test_compressor.py::test_modelo_debate_y_critica_es_haiku PASSED [ 53%]
backend/tests/test_compressor.py::test_modelo_reflexion_configurable PASSED [ 54%]
backend/tests/test_compressor.py::test_fail_open_sigue PASSED            [ 55%]
backend/tests/test_compressor.py::test_compresion_registra_gasto PASSED  [ 56%]
backend/tests/test_compressor.py::test_acta_vacia_registra_gasto PASSED  [ 57%]
backend/tests/test_compressor.py::test_excepcion_no_registra_gasto PASSED [ 58%]
backend/tests/test_compressor.py::test_fallo_al_registrar_no_rompe PASSED [ 58%]
backend/tests/test_config.py::test_env_var_wins_over_dotenv PASSED       [ 59%]
backend/tests/test_llm.py::test_stream_turn_yields_tokens_then_usage PASSED [ 60%]
backend/tests/test_llm.py::test_stream_turn_cost_zero_for_unknown_model PASSED [ 61%]
backend/tests/test_llm.py::test_opus_4_8_price PASSED                    [ 62%]
backend/tests/test_llm.py::test_haiku_4_5_price PASSED                   [ 63%]
backend/tests/test_llm.py::test_cache_multipliers PASSED                 [ 64%]
backend/tests/test_orchestrator.py::test_run_turn_yields_sse_start_tokens_done PASSED [ 65%]
backend/tests/test_orchestrator.py::test_run_turn_saves_human_message_first PASSED [ 66%]
backend/tests/test_orchestrator.py::test_run_turn_empty_roster_yields_only_turn_complete PASSED [ 66%]
backend/tests/test_orchestrator.py::test_parse_mention_exact_match PASSED [ 67%]
backend/tests/test_orchestrator.py::test_parse_mention_accent_insensitive PASSED [ 68%]
backend/tests/test_orchestrator.py::test_parse_mention_case_insensitive PASSED [ 69%]
backend/tests/test_orchestrator.py::test_parse_mention_no_match_returns_none PASSED [ 70%]
backend/tests/test_orchestrator.py::test_parse_mention_no_at_symbol PASSED [ 71%]
backend/tests/test_orchestrator.py::test_run_turn_save_human_false_skips_human_insert PASSED [ 72%]
backend/tests/test_orchestrator.py::test_run_turn_mention_filters_to_one_speaker PASSED [ 73%]
backend/tests/test_orchestrator.py::test_reflexion_turn_yields_exactly_one_persona_reply_with_reflexion_andamio PASSED [ 74%]
backend/tests/test_orchestrator.py::test_reflexion_mention_with_single_profile_still_one_reply PASSED [ 75%]
backend/tests/test_orchestrator.py::test_reflexion_unknown_mention_still_one_reply PASSED [ 75%]
backend/tests/test_orchestrator.py::test_reflexion_otra_ronda_one_reply_and_no_new_human_message PASSED [ 76%]
backend/tests/test_orchestrator.py::test_reflexion_turn_with_two_active_profiles_errors_without_calling_llm PASSED [ 77%]
backend/tests/test_profiles_api.py::test_create_profile PASSED           [ 78%]
backend/tests/test_profiles_api.py::test_list_profiles PASSED            [ 79%]
backend/tests/test_profiles_api.py::test_get_profile PASSED              [ 80%]
backend/tests/test_profiles_api.py::test_get_profile_not_found PASSED    [ 81%]
backend/tests/test_profiles_api.py::test_patch_profile PASSED            [ 82%]
backend/tests/test_profiles_api.py::test_patch_profile_not_found PASSED  [ 83%]
backend/tests/test_profiles_api.py::test_delete_profile PASSED           [ 83%]
backend/tests/test_profiles_api.py::test_delete_profile_not_found PASSED [ 84%]
backend/tests/test_queries.py::test_total_suma_mensajes_y_utilidad PASSED [ 85%]
backend/tests/test_queries.py::test_insert_llm_usage_inserta_la_fila PASSED [ 86%]
backend/tests/test_schema.py::test_init_sql_channel_mode_enum_includes_all_modes PASSED [ 87%]
backend/tests/test_schema.py::test_init_sql_tiene_llm_usage PASSED       [ 88%]
backend/tests/test_schema.py::test_migracion_002_coincide_con_init_sql PASSED [ 89%]
backend/tests/test_stream.py::test_post_message_streams_sse PASSED       [ 90%]
backend/tests/test_stream.py::test_post_message_404_unknown_channel PASSED [ 91%]
backend/tests/test_stream.py::test_post_round_streams_sse PASSED         [ 91%]
backend/tests/test_stream.py::test_post_round_404_unknown_channel PASSED [ 92%]
backend/tests/test_stream.py::test_post_round_400_no_human_messages PASSED [ 93%]
backend/tests/test_synthesizer.py::test_reflexion_synthesis_uses_patterns_template PASSED [ 94%]
backend/tests/test_synthesizer.py::test_reflexion_synthesis_asks_for_plain_markdown_without_code_fence PASSED [ 95%]
backend/tests/test_synthesizer.py::test_other_modes_keep_the_original_template[debate] PASSED [ 96%]
backend/tests/test_synthesizer.py::test_other_modes_keep_the_original_template[critica] PASSED [ 97%]
backend/tests/test_synthesizer.py::test_sintesis_registra_gasto_y_devuelve_total PASSED [ 98%]
backend/tests/test_synthesizer.py::test_sintesis_cacheada_no_registra PASSED [ 99%]
backend/tests/test_synthesizer.py::test_done_sin_total_si_falla_la_bd PASSED [100%]

=============================== warnings summary ===============================
backend/tests/test_stream.py::test_post_message_streams_sse
backend/tests/test_stream.py::test_post_round_streams_sse
  /data/agora/.venv/lib/python3.11/site-packages/anyio/_backends/_asyncio.py:605: DeprecationWarning: Passing 'msg' argument to Task.cancel() is deprecated since Python 3.11, and scheduled for removal in Python 3.14.
    should_retry = scope._deliver_cancellation(origin) or should_retry

backend/tests/test_stream.py::test_post_message_streams_sse
backend/tests/test_stream.py::test_post_round_streams_sse
  /data/agora/.venv/lib/python3.11/site-packages/anyio/_backends/_asyncio.py:605: DeprecationWarning: Passing 'msg' argument to Future.cancel() is deprecated since Python 3.11, and scheduled for removal in Python 3.14.
    should_retry = scope._deliver_cancellation(origin) or should_retry

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================= 112 passed, 4 warnings in 1.34s ========================
cd frontend && npx vitest run

 RUN  v4.1.8 /data/agora-fase1/frontend


 Test Files  8 passed (8)
      Tests  30 passed (30)
   Start at  22:48:28
   Duration  4.31s (transform 323ms, setup 757ms, import 1.14s, tests 1.26s, environment 7.66s)

```
