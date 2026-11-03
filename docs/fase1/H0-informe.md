# H0 — Informe: línea base, precios y BD de desarrollo

Responde a: 43ba67d (PLAN.md, apertura de la fase)

## Hecho

Commit `ffa63b1` en `fase1-reflexion-ajustes` (worktree `/data/agora-fase1`).

1. **Línea base** (antes de tocar nada, `make test`): backend **84/84**, frontend **26/26**. Ningún
   fallo. 4 warnings de deprecación de `anyio` en `test_stream.py` (`Task.cancel(msg)`), ajenos a la fase.
   El `tomorrow.md` decía 81: `94b6814` añadió 3 pruebas después.
2. **Precios** en `backend/services/llm.py`: Opus 4.8 → `5e-6`/`25e-6`, Haiku 4.5 → `1e-6`/`5e-6`.
   Sonnet sin cambios.
3. **`compute_cost(model, usage) -> Decimal`**: `usage` es un **dict** con las claves de la API
   (`input_tokens`, `output_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`;
   las que falten valen 0). Mismo redondeo (`round(…, 8)` → `Decimal(str(…))`) y mismos
   multiplicadores. Añado `usage_dict(sdk_usage)` para pasar el objeto del SDK a ese dict; lo usa
   `stream_turn` y lo usarán compresor y síntesis en H2. `stream_turn` devuelve lo mismo que antes.
4. **`deploy/agora-backend.service`**: idéntica a la instalada salvo `EnvironmentFile=` eliminado y
   `Environment=DB_NAME=tertulia_db` (D22). `systemd-analyze verify` no da errores de esta unidad.
5. **`scripts/crear_bd_dev.sh [bd]`** (por defecto `tertulia_dev`): `CREATE DATABASE IF NOT EXISTS`
   + `GRANT`, `init.sql`, `migrations/*.sql` en orden, y copia de **solo** `profiles` desde
   `tertulia_db` (`mariadb-dump --no-create-info --replace --single-transaction`). Credenciales del
   `.env` de la raíz del repo, contraseña por `MYSQL_PWD` (no sale en `ps`). Comprobado: con
   `tertulia_db` de destino aborta con exit 1. **No lo he ejecutado** contra `tertulia_dev`: lo
   ejecuta Josem.
6. **Arranque de desarrollo**: `.env` del worktree copiado con `DB_NAME=tertulia_dev`. Probado
   `uvicorn` del worktree en **:8011**: `GET /profiles` devuelve los 3 perfiles de `tertulia_dev`
   (Sócrates, Analista TCC, Orson), no los de producción. Parado después. Comando documentado en el
   `CLAUDE.md` del repo («Desarrollo: BD y puertos (D22)»).

**Pruebas:** backend **88/88** (84 + 4 normativas: `test_opus_4_8_price`, `test_haiku_4_5_price`,
`test_cache_multipliers`, `test_env_var_wins_over_dotenv`, copiadas tal cual); frontend **26/26**.

## Gasto

0.

## Desviaciones

- **El script no necesita sudo.** `josem` tiene `ALL PRIVILEGES ON *.*` en MariaDB y `tertulia_dev`
  ya existía (de la fase reflexion: 3 perfiles, 2 canales de prueba, todas las tablas). Josem lo
  puede ejecutar sin sudo.
- **REPLACE con `FOREIGN_KEY_CHECKS=0`.** `init.sql` inserta un perfil semilla con id 1 y un canal que
  lo referencia. Un `REPLACE` de `profiles` choca con `ON DELETE RESTRICT` de `channel_profiles`
  aunque el id se conserve. Con las comprobaciones desactivadas solo en la importación, las
  referencias siguen siendo válidas y el script es idempotente. Coste: un perfil creado solo en dev
  (p. ej. el clon Opus de H3) cuyo id llegue a existir en producción queda sobrescrito en la
  siguiente ejecución. Lo dejo comentado en el script.
- **`Makefile` → `install-services`** copia ahora `deploy/agora-backend.service` en vez del
  `agora-backend.service` de la raíz. Si no, un `make install-services` reinstalaría la unidad con
  `EnvironmentFile=`. El fichero de la raíz sigue en el repo (ver decisión 2).
- **Backend y Vite en el worktree:** uso `/data/agora/.venv` solo para ejecutar (no he instalado
  nada en él). `npm ci` en `frontend/` del worktree para poder correr vitest (sus `node_modules`
  están en `.gitignore`).

## Decisiones que necesito

1. **Sonnet 4.6 y `temperature`: el plan y el código dicen cosas distintas, y H1 depende de ello.**
   El plan, verificado con la skill, dice que `claude-sonnet-4-6` **acepta** `temperature`. Pero
   `_MODELS_NO_TEMPERATURE` en `llm.py` lo incluye, y `CLAUDE.md` («Quirks») dice que da 400. La
   prueba normativa de H1 `test_modelo_reflexion_es_sonnet_por_defecto` espera `temperature == 0.2`
   con Sonnet, y `_update_acta` debe decidirlo con `_MODELS_NO_TEMPERATURE`. Con el conjunto
   actual, esa prueba falla. Opciones:
   - (a) Sacar Sonnet de `_MODELS_NO_TEMPERATURE`. Pasa la prueba, pero cambia también los turnos:
     los perfiles Sonnet empezarían a enviar su `temperature` guardada. Antes conviene comprobarlo
     con una llamada real (paso [API], céntimos).
   - (b) Corregir la prueba para que espere que no haya `temperature` con Sonnet. Es una prueba
     normativa: la cambia el arquitecto, no yo.
2. **`agora-backend.service` de la raíz** queda duplicado y obsoleto frente a `deploy/`. ¿Lo borro
   en esta fase? Por cierto, `install-services` también habilita y arranca `agora-frontend` (Vite
   :5173), que según `CLAUDE.md` debe seguir deshabilitado en producción. No lo he tocado.
3. **`/data/agora/.env` sigue con `DB_NAME=tertulia_db`.** D22 dice que el `.env` apunta a
   desarrollo. Con la unidad nueva instalada, Josem debería cambiar `DB_NAME=tertulia_dev` en ese
   `.env`; si no, un script ejecutado a mano en `/data/agora` sigue escribiendo en producción. El
   plan no lo dice. ¿Se añade a los pasos de Josem? Va justo después de instalar la unidad y
   reiniciar.

## Para Josem (antes de H1)

```bash
/data/agora-fase1/scripts/crear_bd_dev.sh            # sin sudo
sudo cp /data/agora-fase1/deploy/agora-backend.service /etc/systemd/system/agora-backend.service
sudo systemctl daemon-reload && sudo systemctl restart agora-backend
# comprobar que en :5151 ves tus canales; luego, si se aprueba la decisión 3:
sed -i 's/^DB_NAME=.*/DB_NAME=tertulia_dev/' /data/agora/.env
```
