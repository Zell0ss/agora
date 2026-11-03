---
fase: 1
titulo: Ajustes al modo reflexion tras la primera prueba real
plan: arquitecto
contrato: sí — tabla nueva `llm_usage`, total de coste del canal, evento SSE `done` de la síntesis, configuración del compresor por modo
decisiones: D19, D20, D21, D22 (docs-disenio/agora-disenio-decisiones.md §3)
fecha: 2026-11-03
---

# Fase 1 — Ajustes al modo `reflexion`

Origen: el parche de Josem tras la primera sesión real con el Analista TCC, revisado contra el
código (fallos de precio, de BD de producción y de cobertura), más el gasto de las llamadas de
utilidad en el total del canal (petición de Josem, D21).

**Dónde se trabaja:** worktree `/data/agora-fase1`, rama `fase1-reflexion-ajustes`.
`/data/agora` se queda en `main` (sirve `agora-backend`). El registro de decisiones está en
`/data/agora/docs-disenio/` (ignorado por git: léelo desde ahí, no existe en el worktree).

**Reglas de la fase:**
- Sin deploy, reinicio ni merge: los hace Josem.
- No se tocan canales, mensajes ni perfiles existentes de `tertulia_db`.
- Pasos **[API]** solo con el «sí» de Josem en el chat, y anotado en el informe.
- Si algo choca con el código real, para y pregunta.
- Cita `D<n>` en el código en la costura que gobierna.

## Lista previa (§4 de la convención)

- **¿Borra o sobrescribe datos?** Las pruebas usan mocks de BD (no hay BD de test; ver
  `test_schema.py`): se mantiene. El script de BD de desarrollo (H0) solo **lee** de
  `tertulia_db` (volcado) y escribe en `tertulia_dev`; debe negarse a correr si el destino es
  `tertulia_db`.
- **¿Llama a una API externa?** Sí, en H3. Modelos verificados con la skill `claude-api`
  (2026-11-03): `claude-haiku-4-5-20251001` ($1/$5 por MTok, acepta `temperature`),
  `claude-sonnet-4-6` ($3/$15, acepta `temperature`), `claude-opus-4-8` ($5/$25, **rechaza**
  `temperature` con 400; sin campo `thinking` corre sin razonamiento, igual que hoy con El
  Visionario). Caché: escritura ×1,25, lectura ×0,1. Tope de gasto de H3: **1 USD**; el coste se
  informa por modelo.
- **¿Toca producción?** Sí, y lo ejecuta Josem: crear `tertulia_dev` (sudo), instalar la unidad
  nueva de `agora-backend` (D22), y al cerrar la fase: migración 002 en `tertulia_db`, merge
  `--ff-only`, reinicio, `npm run build` y `reload` de nginx.

---

## H0 — Línea base, precios y BD de desarrollo

1. **Línea base:** `make test` antes de tocar nada. Anota cuántas pasan y cuáles fallan.
2. **Precios** en `backend/services/llm.py`: Opus 4.8 → `5e-6` / `25e-6`; Haiku 4.5 → `1e-6` /
   `5e-6`. Sonnet 4.6 no cambia. Los `cost_usd` históricos de `tertulia_db` no se recalculan.
3. **Función de coste reutilizable:** extrae de `stream_turn` el cálculo a
   `compute_cost(model, usage) -> Decimal` (mismo redondeo, mismos multiplicadores de caché),
   para que la usen también el compresor y la síntesis (H2). `stream_turn` no cambia de forma.
4. **Unidad systemd en el repo** (`deploy/agora-backend.service`): igual que la instalada, pero
   sin `EnvironmentFile=` y con `Environment=DB_NAME=tertulia_db` (D22). pydantic lee el resto
   del `.env` desde `WorkingDirectory=/data/agora`.
5. **`scripts/crear_bd_dev.sh`** (lo ejecuta Josem; idempotente):
   - crea `tertulia_dev` si no existe y da permisos al usuario de `.env`;
   - aplica `backend/db/init.sql` y `backend/db/migrations/*.sql` en orden;
   - copia **solo la tabla `profiles`** de `tertulia_db` (volcado de datos, sin canales ni mensajes);
   - aborta si el nombre de destino es `tertulia_db`.
6. **Arranque de desarrollo:** backend del worktree en **:8011** (`--reload`), Vite en :5173 con
   `API_TARGET=http://localhost:8011`. `.env` del worktree: **copia** (no symlink) con
   `DB_NAME=tertulia_dev`. Documenta el comando en el `CLAUDE.md` del repo.

**Pruebas normativas H0** (cópialas tal cual y hazlas pasar):

```python
# backend/tests/test_llm.py
from decimal import Decimal
from backend.services.llm import compute_cost

def test_opus_4_8_price():
    assert compute_cost("claude-opus-4-8", {"input_tokens": 1_000_000, "output_tokens": 0}) == Decimal("5")
    assert compute_cost("claude-opus-4-8", {"input_tokens": 0, "output_tokens": 1_000_000}) == Decimal("25")

def test_haiku_4_5_price():
    assert compute_cost("claude-haiku-4-5-20251001", {"input_tokens": 1_000_000, "output_tokens": 1_000_000}) == Decimal("6")

def test_cache_multipliers():
    # Sonnet 4.6: escritura ×1,25, lectura ×0,1
    c = compute_cost("claude-sonnet-4-6", {"input_tokens": 0, "output_tokens": 0,
                                           "cache_creation_input_tokens": 1_000_000,
                                           "cache_read_input_tokens": 1_000_000})
    assert c == Decimal("4.05")

# backend/tests/test_config.py
def test_env_var_wins_over_dotenv(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=x\nDB_USER=u\nDB_PASSWORD=p\nDB_NAME=tertulia_dev\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DB_NAME", "tertulia_db")
    from backend.config import Settings
    assert Settings().db_name == "tertulia_db"
```

El formato exacto de `usage` en `compute_cost` (dict o el objeto del SDK) lo eliges tú; si eliges
el objeto, adapta solo la construcción de la entrada en estas pruebas, no los valores esperados.

**Parada H0:** informe `docs/fase1/H0-informe.md`. Josem ejecuta el script y la unidad antes de H1.

---

## H1 — Prompts de `reflexion` y compresor por modo (D19, D20)

1. **`ANDAMIO_REFLEXION`:** integra las siete reglas del parche, en el estilo del andamio actual
   (prosa, segunda persona). La frase vigente «Una pregunta por respuesta, no varias.» se
   **sustituye** por la regla nueva, no se duplica. La cláusula de crisis queda la última.
   Texto de las reglas, literal o con retoques mínimos de estilo:

   > No afirmes nada sobre el historial de Josem que no esté en el acta o en esta conversación. No digas "llevas mucho tiempo", "siempre te pasa" o "lo hemos visto antes" salvo que esté escrito ahí. Si intuyes un patrón sin evidencia, pregúntalo en vez de afirmarlo.
   >
   > Haz una sola pregunta por respuesta. Una. Si tienes dos, elige la más importante.
   >
   > Atiende primero a lo que Josem siente, incluidas las sensaciones corporales que describa, antes de pasar al análisis cognitivo. Reflejarlo brevemente es parte de la validación.
   >
   > Cuando una pregunta socrática da un resultado inesperado o negativo, quédate ahí. Por ejemplo, si preguntas por una excepción y la respuesta es "creo que no", no pases a otra cosa: explora si es un dato real o si el recuerdo puede estar filtrado.
   >
   > Analiza también los pensamientos de Josem sobre otras personas, no solo sobre sí mismo. Las generalizaciones y etiquetas sobre terceros ("siempre está a la defensiva") son distorsiones igual de relevantes. Recuerda que solo oyes una versión de la historia.
   >
   > Si Josem comenta algo sobre cómo le sienta el propio ejercicio de registrar o escribir, recógelo: es información útil sobre su método.
   >
   > Al cerrar una sesión no uses fórmulas de compañía permanente ("aquí estaré"). Basta con un cierre cálido y breve.

   («el usuario» → «Josem», como ya dice el andamio.)
2. **`_INSTRUCTIONS_REFLEXION`:** añade la regla: «Registra en "Patrones recurrentes" solo lo que
   aparezca de forma explícita en los mensajes o en el acta anterior. No infieras historia previa.
   Indica para cada patrón en cuántas situaciones distintas ha aparecido.» Sustituye a la línea
   actual de «frecuencia aproximada»; conserva «no elimines un patrón solo porque no salga».
3. **Modelo del compresor por modo (D19):** en `Settings`, `compressor_model_default =
   "claude-haiku-4-5-20251001"` y `compressor_model_reflexion = "claude-sonnet-4-6"`
   (sobrescribibles por entorno). `_update_acta` elige por modo. `temperature=0.2` solo si el
   modelo no está en `_MODELS_NO_TEMPERATURE` (impórtalo de `llm.py`, no lo dupliques). Fail-open
   igual. Los logs del compresor dicen el modelo usado, no «Haiku».
4. **Clon «Analista TCC (Opus)»:** `scripts/seed_analista_tcc.py` admite `--opus`, que crea el
   clon importando el **mismo** `SYSTEM_PROMPT` y los mismos campos salvo `name` y
   `model="claude-opus-4-8"`. Solo se da de alta en `tertulia_dev` (H3); a producción solo si
   Josem lo decide.

**Pruebas normativas H1:**

```python
# backend/tests/test_andamio.py
from backend.services.andamio import ANDAMIO_REFLEXION, ANDAMIO_DEBATE, ANDAMIO_CRITICA

def test_reflexion_no_afirma_historial():
    assert "que no esté en el acta o en esta conversación" in ANDAMIO_REFLEXION

def test_reflexion_una_sola_pregunta():
    assert "Si tienes dos, elige la más importante" in ANDAMIO_REFLEXION
    assert "no varias" not in ANDAMIO_REFLEXION  # sustituida, no duplicada

def test_reflexion_reglas_nuevas():
    for frase in ("sensaciones corporales", "quédate ahí", "solo oyes una versión",
                  "cómo le sienta el propio ejercicio", "compañía permanente"):
        assert frase in ANDAMIO_REFLEXION, frase

def test_reflexion_crisis_sigue_al_final():
    assert ANDAMIO_REFLEXION.rstrip().endswith("No retomes el ejercicio en esa respuesta.")

def test_debate_y_critica_no_cambian():
    # Copia literal de ANDAMIO_DEBATE y ANDAMIO_CRITICA tal como están en main (321b010),
    # pegada en el test como constantes _DEBATE_H0 y _CRITICA_H0.
    assert ANDAMIO_DEBATE == _DEBATE_H0
    assert ANDAMIO_CRITICA == _CRITICA_H0

# backend/tests/test_compressor.py
def test_instrucciones_reflexion_no_infieren():
    assert "No infieras historia previa" in _INSTRUCTIONS_REFLEXION
    assert "en cuántas situaciones distintas" in _INSTRUCTIONS_REFLEXION

def test_instrucciones_debate_no_cambian():
    assert _INSTRUCTIONS == _INSTRUCTIONS_H0  # copia literal de main

# Con _client.messages.create mockeado, capturando kwargs:
async def test_modelo_reflexion_es_sonnet_por_defecto(): ...      # model == "claude-sonnet-4-6", temperature == 0.2
async def test_modelo_debate_y_critica_es_haiku(): ...            # model == "claude-haiku-4-5-20251001" en los dos
async def test_modelo_reflexion_configurable(): ...               # settings.compressor_model_reflexion = "claude-opus-4-8" → model opus y SIN clave temperature
async def test_fail_open_sigue(): ...                             # create lanza → maybe_compress no propaga y no inserta summary
```

**Parada H1:** anexo en el informe (o `H1-informe.md`).

---

## H2 — El gasto de compresión y síntesis suma al canal (D21)

1. **Migración** `backend/db/migrations/002_llm_usage.sql` y la misma tabla en `init.sql`:

   ```sql
   CREATE TABLE IF NOT EXISTS llm_usage (
     id          BIGINT AUTO_INCREMENT PRIMARY KEY,
     channel_id  INT NOT NULL,
     kind        ENUM('compresion','sintesis') NOT NULL,
     model       VARCHAR(64) NOT NULL,
     tokens_in   INT NULL,
     tokens_out  INT NULL,
     cost_usd    DECIMAL(10,6) NOT NULL,
     created_at  TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
     KEY idx_channel (channel_id),
     FOREIGN KEY (channel_id) REFERENCES channels(id) ON DELETE CASCADE
   ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
   ```
2. **Query** `insert_llm_usage(channel_id, kind, model, tokens_in, tokens_out, cost_usd)`.
   `get_total_cost_usd` = suma de `messages.cost_usd` + suma de `llm_usage.cost_usd` (una sola
   consulta o dos, como prefieras; `COALESCE` a 0 en las dos).
3. **Compresor:** tras cada respuesta del modelo, inserta una fila `compresion` con
   `compute_cost`. También si el acta llega vacía y se descarta (se pagó). Si la llamada lanza
   excepción, no hay fila. Un fallo al insertar la fila **no** rompe el turno (fail-open, log de error).
4. **Síntesis:** al terminar el stream con éxito, fila `sintesis` con el dict de uso que ya da
   `stream_turn` (hoy se descarta). Caché servida → sin fila. El evento `done` de la síntesis
   lleva siempre `total_cost_usd` (string, como en `TURN_COMPLETE`), también en caché.
5. **Frontend:** al recibir el `done` de la síntesis, el total de coste del canal en la UI se
   actualiza con `total_cost_usd`, por el mismo camino que usa `TURN_COMPLETE`. La compresión ya
   entra sola: ocurre antes del turno, y `TURN_COMPLETE` lee el total después.

**Pruebas normativas H2:**

```python
# backend/tests/test_schema.py
def test_init_sql_tiene_llm_usage():
    sql = INIT_SQL.read_text()
    assert "CREATE TABLE IF NOT EXISTS llm_usage" in sql
    assert re.search(r"kind\s+ENUM\('compresion','sintesis'\)", sql)

# backend/tests/test_compressor.py  (mocks de BD y de _client)
async def test_compresion_registra_gasto(): ...       # insert_llm_usage llamado 1 vez, kind="compresion", model del modo, cost_usd = compute_cost(...)
async def test_acta_vacia_registra_gasto(): ...       # texto "" → no inserta summary, sí inserta llm_usage
async def test_excepcion_no_registra_gasto(): ...     # create lanza → insert_llm_usage no llamado
async def test_fallo_al_registrar_no_rompe(): ...     # insert_llm_usage lanza → maybe_compress no propaga y el summary sí se guarda

# backend/tests/test_synthesizer.py
async def test_sintesis_registra_gasto_y_devuelve_total(): ...   # insert_llm_usage kind="sintesis"; evento done con total_cost_usd
async def test_sintesis_cacheada_no_registra(): ...              # caché vigente → insert_llm_usage no llamado; done con total_cost_usd

# backend/tests/test_channels_api.py o donde viva la query
async def test_total_suma_mensajes_y_utilidad(): ...  # mensajes 0.10 + utilidad 0.05 → Decimal("0.15"); canal sin filas en llm_usage → solo mensajes
```

Y una prueba de frontend (vitest): el store actualiza el total del canal al procesar un `done`
de síntesis con `total_cost_usd`.

**Parada H2:** informe. Incluye la salida de `make test` completa.

---

## H3 — Verificación con API [API] (en `tertulia_dev`, backend :8011)

Necesita el «sí» de Josem. Tope: 1 USD en total.

1. **Comparación de perfiles:** alta del clon en `tertulia_dev` (`seed_analista_tcc.py --opus`
   contra :8011). Dos canales `reflexion`, uno por perfil, con **la misma primera entrada** (la
   da Josem; si no, una inventada y neutra, sin datos personales reales). Informa de la respuesta
   completa de cada uno y su `cost_usd`.
2. **Comparación del compresor:** un trozo fijo de ~20 mensajes de `reflexion` sintético
   (`backend/tests/fixtures/reflexion_chunk.json`, escrito por ti, con al menos una situación que
   **invite** a inventar historia, p. ej. «otra vez me ha pasado» sin antecedente). Pásalo por
   `_update_acta` con Haiku y con Sonnet (script aparte, no test de `make test`). Informa de las
   dos actas, su coste, y si alguna afirma historia que no está en el trozo (falsación de D19).
3. **Gasto en el total:** lanza una síntesis en uno de los canales y comprueba que el total del
   canal sube en la UI y en `GET` del canal en la cantidad de la fila `sintesis`.
4. `make test` sin fallos nuevos respecto a la línea base de H0.

**Parada H3:** informe con gasto por modelo y autorización anotada. Después, Josem: migración 002
en `tertulia_db`, merge `--ff-only` desde `/data/agora`, reinicio de `agora-backend`, build del
frontend y `reload` de nginx; y decide si el clon Opus pasa a producción.

## Para el programador

Responde a: — (abre la fase; no hay mensaje tuyo previo).

1. Trabaja en `/data/agora-fase1` (rama `fase1-reflexion-ajustes`). Copia el `.env` (no symlink)
   y pon `DB_NAME=tertulia_dev`.
2. Empieza por **H0**, en el orden de sus pasos, y para al terminarlo con `docs/fase1/H0-informe.md`.
   No sigas a H1 sin un «adelante».
3. Las pruebas normativas se copian y se hacen pasar; no se cambian. Si alguna no encaja con el
   código, para y pregunta en «Decisiones que necesito».
4. Nada de API, reinicios ni toques a `tertulia_db` en H0.

---

## H4 — Temperatura real, perfil flexible y clon en producción (D23, D24, D25)

Añadido el 2026-11-03, después de H3. Decidido por Josem; ver `H3-revision.md`.

1. **D23:** saca `claude-sonnet-4-6` de `_MODELS_NO_TEMPERATURE`, que queda en `{"claude-opus-4-8"}`,
   con un comentario que cite D23 y H3.0. Corrige la sección «Quirks» del `CLAUDE.md`: Opus 4.8 da 400
   con `temperature`; Sonnet 4.6 y Haiku 4.5 la aceptan. Actualiza también la docstring de
   `seed_analista_tcc.py`, que dice que no se envía.
2. **Plantillas del compresor de `reflexion`:** «el usuario» → «Josem» (en `_FORMAT_REFLEXION`, en
   las dos líneas que lo dicen). El andamio ya lo llama Josem, y en H3.2 las tres actas decían
   «Usuario».
3. **D24, prompt del perfil:** en `SYSTEM_PROMPT` de `seed_analista_tcc.py`, sustituye el bloque
   desde `Estructura de respuesta:` hasta el `5.` incluido (sin tocar el «Ejemplo de tono») por este
   texto literal:

   ```
   Elementos de una respuesta (no todos en cada respuesta: elige los que pida el momento):
   - Validación breve de la emoción o la situación.
   - Identificación de la distorsión o distorsiones, nombradas con precisión.
   - Una pregunta socrática concreta para examinar la evidencia o generar alternativas.
   - Una reformulación más equilibrada, solo después de que Josem haya respondido a la pregunta que la prepara, y dejando espacio para que la ajuste.
   - Si el acta muestra un patrón recurrente relacionado, señálalo e invita a reflexionar sobre él (frecuencia, contextos, efecto emocional) sin forzar conclusiones.

   Escribe en prosa conversacional, sin titulillos.
   ```
4. **`seed_analista_tcc.py --update [BASE_URL]`:** para cada uno de los dos perfiles («Analista TCC»
   y «Analista TCC (Opus)», si existen), lee su `system_prompt` actual por la API, sustituye **solo**
   ese bloque y hace `PATCH /profiles/{id}` con `system_prompt`. Si el bloque antiguo no aparece
   literal (Josem pudo editar el perfil en el editor), **no toca ese perfil** y lo dice. Es
   idempotente: si ya tiene el bloque nuevo, no hace nada. Sin `BASE_URL`, apunta a :8011.
5. **[API] opcional, dentro del tope de 1 USD de H3** (lo gastado hasta ahora: 0,082). Solo con el
   «sí» de Josem en tu ventana: `--update` contra :8011 y un turno nuevo con la frase de H3.1 en dos
   canales nuevos (Sonnet y Opus). Informa de las dos respuestas, con su coste, junto a las de H3.1.

**Pruebas normativas H4** (la primera **sustituye** a la de H1-revision §2.1):

```python
# backend/tests/test_compressor.py
async def test_modelo_reflexion_es_sonnet_por_defecto(): ...   # model == "claude-sonnet-4-6" y temperature == 0.2 (D23)
async def test_modelo_reflexion_configurable(): ...            # se mantiene: opus → SIN temperature

def test_plantilla_reflexion_dice_josem():
    assert "usuario" not in _FORMAT_REFLEXION.lower()

# backend/tests/test_llm.py
async def test_stream_turn_envia_temperature_a_sonnet(): ...   # kwargs["temperature"] == 0.4 con claude-sonnet-4-6
async def test_stream_turn_no_envia_temperature_a_opus(): ...  # "temperature" not in kwargs con claude-opus-4-8

# backend/tests/test_seed_analista.py (importa el script)
def test_prompt_flexible():
    assert "no todos en cada respuesta" in SYSTEM_PROMPT
    assert "solo después de que Josem haya respondido" in SYSTEM_PROMPT
    assert "Estructura de respuesta:" not in SYSTEM_PROMPT
    assert "Ejemplo de tono" in SYSTEM_PROMPT

def test_clon_mismo_prompt():
    assert PROFILE_OPUS["system_prompt"] == PROFILE["system_prompt"]

def test_update_sustituye_solo_el_bloque(): ...      # prompt viejo + texto extra antes y después → solo cambia el bloque
def test_update_no_toca_prompt_editado(): ...        # sin el bloque antiguo literal → devuelve None / no hace PATCH
def test_update_idempotente(): ...                   # con el bloque nuevo → no hace PATCH
```

**Parada H4:** `H4-informe.md`.

## Cierre de la fase (Josem, tras aprobar H4)

En `/data/agora`, en este orden:
1. Migración 002 en `tertulia_db`: `sudo mariadb tertulia_db < backend/db/migrations/002_llm_usage.sql`
   (antes, copia de seguridad: `sudo mariadb-dump tertulia_db > ~/backups/agora-pre-fase1-$(date +%Y%m%d%H%M).sql`).
2. `git merge --ff-only fase1-reflexion-ajustes`.
3. `sudo systemctl restart agora-backend`, y `journalctl -u agora-backend -n 30` sin errores.
4. `cd frontend && npm run build && sudo systemctl reload nginx`.
5. Perfiles: `python scripts/seed_analista_tcc.py --update http://127.0.0.1:8001` y
   `python scripts/seed_analista_tcc.py --opus http://127.0.0.1:8001`.
6. `git worktree remove /data/agora-fase1`.
