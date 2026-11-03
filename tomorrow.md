# tomorrow.md — Agora

## Punto de parada (2026-11-03)
**Fase 1 (ajustes a reflexion) aprobada y pendiente del cierre de Josem.** Rama
`fase1-reflexion-ajustes`, worktree `/data/agora-fase1`; último commit de código `e16fa54`.
Tests en la rama: backend 124/124, frontend 30/30. Buzón: `docs/fase1/` (último, H4-revision §4).
Gasto de API de la fase: 0,082 USD (H3).

## Siguiente paso
1. **Josem: cierre de la fase**, en `/data/agora` y **en este orden** (`docs/fase1/PLAN.md` § «Cierre»):
   copia de seguridad → migración 002 en `tertulia_db` → `git merge --ff-only fase1-reflexion-ajustes`
   → reinicio de `agora-backend` → build del frontend → `seed_analista_tcc.py --update` y `--opus`
   contra :8001 → `git worktree remove /data/agora-fase1`.
2. Opcional, antes del cierre: paso 5 de H4 [API] (turno con el prompt flexible contra :8011, unos 0,03 USD).
   Solo con el «sí» de Josem.
3. Pendiente desde antes: decidir si `scripts/rx.sh` (sin versionar, en `/data/agora`) se commitea o se borra.

## Gotchas
- **La migración 002 va antes del reinicio.** Con el código nuevo y sin la tabla `llm_usage`,
  `get_total_cost_usd` falla y el `TURN_COMPLETE` de cada turno da error.
- **Desde H3, `/data/agora/.env` apunta a `tertulia_dev`.** Producción la fija solo la unidad
  (`Environment=DB_NAME=tertulia_db`, D22). Un script ejecutado a mano en `/data/agora` va a desarrollo.
- **D23:** tras el reinicio, todos los perfiles Sonnet envían su `temperature` guardada (antes iban a
  1.0). La tabla de valores está en `docs/fase1/H4-informe.md`; Josem tiene que confirmarlos.
- `tertulia_dev` tiene restos de H3: los canales 3 y 4, el clon Opus (id 13) y una fila en
  `llm_usage`. `scripts/crear_bd_dev.sh` es idempotente y no los borra.
- `docs-disenio/` está en `.gitignore`: el registro D<n> canónico solo existe en disco. Hay copia
  versionada en el vault (`30-projects/agora/ADR-reflexion.md`).
- `npm run build` en `/data/agora/frontend` equivale a desplegar el frontend (nginx sirve `dist/`).
- La síntesis localiza al Moderador por `funcion LIKE '%moderador%'` (hoy Orson, id 6). Sin él
  responde HTTP 200 con un evento SSE `error`.
- La síntesis de reflexion usa `type: reflexion-sintesis` y `tags: [reflexion]`; si el vault filtra
  por `tertulia-sintesis`, no las recoge.

## Bloqueos
Ninguno por parte del programador. El cierre espera a Josem.
