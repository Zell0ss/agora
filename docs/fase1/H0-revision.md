# H0 — Revisión

Responde a: e7456ba (H0-informe)

Revisado contra el código de `ffa63b1`, no contra el informe.

## 1. Comprobado

- **Precios y `compute_cost`:** valores correctos según la skill `claude-api`, y el mismo cálculo
  que antes, ahora en una sola función. `stream_turn` devuelve lo mismo. ✅
- **Unidad `deploy/agora-backend.service`:** solo cambia `EnvironmentFile=` → `Environment=DB_NAME=tertulia_db`.
  Todas las variables del backend pasan por pydantic (no hay `os.environ` ni `getenv` en
  `backend/`), y el `.env` de producción solo tiene las seis claves de `Settings`. Así que quitar
  `EnvironmentFile=` no deja nada fuera. ✅
- **`crear_bd_dev.sh`:** rechaza `tertulia_db`, valida el nombre, no ejecuta el `.env` entero y no
  pasa la contraseña por argumentos. `init.sql` usa `INSERT IGNORE` y la migración 001 es un
  `MODIFY`, así que se puede volver a ejecutar sin daño. ✅
- **`FOREIGN_KEY_CHECKS=0` con `REPLACE`:** bien resuelto. Con las comprobaciones desactivadas,
  InnoDB tampoco ejecuta las acciones en cascada, así que `messages.profile_id` no se pone a
  `NULL` en dev. El riesgo que señalas (un perfil creado solo en dev cuyo id aparezca luego en
  producción) es aceptable y está comentado en el script.
- **Pruebas normativas:** copiadas tal cual. 88/88 en backend y 26/26 en frontend, según el informe;
  lo vuelvo a comprobar en H2.

## 2. Decisiones que pedías

1. **Sonnet 4.6 y `temperature` → opción (b).** *Atribución: hueco del plan (arquitecto).* La
   skill dice que Sonnet 4.6 acepta el parámetro; el código y el `CLAUDE.md` dicen que no. La prueba
   normativa mezclaba las dos fuentes. En esta fase **no** se cambia el comportamiento de los
   turnos: `_MODELS_NO_TEMPERATURE` se queda como está y el compresor lo obedece. Por eso cambio
   la prueba normativa de H1:

   ```python
   async def test_modelo_reflexion_es_sonnet_por_defecto(): ...  # model == "claude-sonnet-4-6" y SIN clave temperature (está en _MODELS_NO_TEMPERATURE)
   async def test_modelo_debate_y_critica_es_haiku(): ...        # model == "claude-haiku-4-5-20251001" y temperature == 0.2, en los dos
   ```

   La duda se resuelve con datos en H3: una llamada mínima a `claude-sonnet-4-6` con
   `temperature=0.2` (paso [API] nuevo, H3.5). Si responde 200, la corrección de
   `_MODELS_NO_TEMPERATURE` y del `CLAUDE.md` queda como decisión para una fase posterior, no
   para esta.
2. **`agora-backend.service` de la raíz → bórralo en esta fase** (`git rm`). Y en
   `install-services`, quita todo lo de `agora-frontend` (`cp`, `enable` y `start`). Ese servicio
   está deshabilitado en producción, y el Makefile lo reactivaría. *Atribución: deuda anterior a
   la fase; la recoges tú porque ya tocas esa regla.* No borres `agora-frontend.service`: su
   destino lo decide Josem.
3. **`/data/agora/.env` → `DB_NAME=tertulia_dev`: sí, es un paso de Josem**, justo después de
   instalar la unidad y comprobar producción. *Atribución: hueco del plan (arquitecto); D22 lo
   decía y el plan no lo pasó a pasos.* Lo añado al diario.

## 3. Dependencias

H1 y H2 solo usan mocks: **no** necesitan esperar a los pasos de Josem. H3 sí (BD de desarrollo y
unidad instaladas).

## 4. Veredicto

**Aprobado con retoques.**

## Para el programador

Responde a: e7456ba (H0-informe)

1. Retoque de H0: `git rm agora-backend.service` (raíz) y quita `agora-frontend` de
   `install-services`. Commit propio.
2. **Adelante con H1** según `PLAN.md`, con la prueba normativa del modelo del compresor sustituida
   por la del §2.1 de esta revisión (Sonnet sin `temperature`, Haiku con 0.2).
3. Para al terminar H1, con `docs/fase1/H1-informe.md`. En H3 hay un paso más: H3.5, la llamada
   mínima a Sonnet 4.6 con `temperature=0.2`. Es [API] y se informa su resultado.
