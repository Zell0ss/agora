# tomorrow.md — Agora

## Punto de parada (2026-11-03)
**Fase 1 (ajustes a reflexion) cerrada y desplegada.** Josem hizo el cierre a las 23:35:
migración 002 en `tertulia_db`, merge de `d82faf7`, reinicio de `agora-backend`, build y perfiles
(Analista TCC con el prompt flexible y el clon «Analista TCC (Opus)», id 13, en producción a prueba,
D25). Después solo se añadieron documentos a la rama (anexo del paso 5 y su revisión). Gasto de API
de la fase: 0,111 USD. Tests: backend 124/124, frontend 30/30.

## Siguiente paso
1. Josem: `git merge --ff-only fase1-reflexion-ajustes` en `/data/agora` (solo documentos) y
   `git worktree remove --force /data/agora-fase1` (tiene `.env` y `logs/` sin versionar).
2. Uso real del modo Reflexión con los dos analistas (D25). Vigilar el indicador de D20: si Sonnet
   cierra con más de una pregunta en más de 1 de cada 5 respuestas, se refuerza la regla
   (H4-revision §5).
3. Pendiente desde antes: decidir si `scripts/rx.sh` (sin versionar, en `/data/agora`) se commitea o se borra.
4. Sin worktree nuevo hasta que haya un encargo nuevo del arquitecto.

## Gotchas
- **Desde H3, `/data/agora/.env` apunta a `tertulia_dev`.** Producción la fija solo la unidad
  (`Environment=DB_NAME=tertulia_db`, D22). Un script ejecutado a mano en `/data/agora` va a desarrollo.
- **D23:** desde el reinicio del cierre, todos los perfiles Sonnet envían su `temperature` guardada
  (antes iban a 1.0). La tabla de valores está en `docs/fase1/H4-informe.md`.
- `tertulia_dev` tiene restos de H3 y H4: los canales 3–6, el clon Opus (id 13) y una fila en
  `llm_usage`. `scripts/crear_bd_dev.sh` es idempotente y no los borra.
- `docs-disenio/` está en `.gitignore`: el registro D<n> canónico solo existe en disco. Hay copia
  versionada en el vault (`30-projects/agora/ADR-reflexion.md`).
- `npm run build` en `/data/agora/frontend` equivale a desplegar el frontend (nginx sirve `dist/`).
- La síntesis localiza al Moderador por `funcion LIKE '%moderador%'` (hoy Orson, id 6). Sin él
  responde HTTP 200 con un evento SSE `error`.
- La síntesis de reflexion usa `type: reflexion-sintesis` y `tags: [reflexion]`; si el vault filtra
  por `tertulia-sintesis`, no las recoge.

## Bloqueos
Ninguno.
