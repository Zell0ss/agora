# tomorrow.md — Agora

## Punto de parada (2026-10-31)
Modo de canal `reflexion` terminado y **desplegado en producción** (migración 001 aplicada,
`agora-backend` reiniciado, frontend construido, perfil Analista TCC con id=12). Tests: backend 81/81,
frontend 26/26. Commits subidos a `origin/main` hasta `bc76328`.

## Siguiente paso
1. Probar Reflexión en producción (:5151) con uso real: 2–3 turnos con el Analista TCC y una síntesis.
2. Registrar las decisiones en `docs-disenio/agora-disenio-decisiones.md` (aún sin D<n>): modo
   `reflexion` al mismo nivel que debate/critica; roster de exactamente un tertuliano sin facilitadores,
   validado al añadir, reactivar, cambiar de modo y al lanzar turno; plantilla de síntesis propia.
3. Decidir si `scripts/rx.sh` (despliegue, ya usado) se commitea o se borra; sigue sin versionar.

## Gotchas
- **Solo hay una BD (`tertulia_db`)**: `.env` y el servicio apuntan a la misma, no hay BD de desarrollo.
  Para pruebas aisladas se creó `tertulia_dev` (sigue existiendo; `DROP` opcional). Con
  `DB_NAME=tertulia_dev` en el entorno se sobrescribe el `.env`.
- Puertos 8002, 8003 y 8004 los usan otros servicios de seb01; el 8013 estaba libre.
- `npm run build` en `frontend/` equivale a desplegar el frontend: nginx sirve `dist/` sin reload.
- `init.sql` solo vale para BDs nuevas; las existentes necesitan `backend/db/migrations/`.
- La temperatura de un perfil con `claude-sonnet-4-6` se guarda pero no se envía a la API (`llm.py`).
- La síntesis localiza al Moderador por `funcion LIKE '%moderador%'` (hoy Orson, id 6). Sin él
  responde HTTP 200 con un evento SSE `error`, fácil de pasar por alto.
- En modo reflexion se puede elegir cualquier tertuliano (también Sócrates u Orson); decisión
  tomada: dejarlo así.
- La síntesis de reflexion usa `type: reflexion-sintesis` y `tags: [reflexion]` en el frontmatter,
  distinto de debate. Si el vault filtra por `tertulia-sintesis`, no las recogerá.
- Copia de seguridad previa a la migración: `~/backups/agora-channels-pre-reflexion-202610312048.sql`.

## Bloqueos
Ninguno.
