# Verificación de proyecto.md — agora

Fuente: `/data/library/mi-wiki/docs/Obsidian/30-projects/agora/proyecto.md`
Fecha verificación: 2026-09-02

## Frontmatter

- **contrato: 1** — NO-COMPROBABLE (campo de metadato interno del vault, no corresponde a ningún artefacto del repo)
- **nombre: agora** — VERIFICADO (coincide con el nombre del repo y CLAUDE.md)
- **ruta: /data/agora** — VERIFICADO (directorio existe, es el repo git correcto)
- **estado: stable** — NO-COMPROBABLE (juicio cualitativo, no hay comando objetivo que lo confirme/refute; dato de contexto: último commit es 2026-06-12, ~2.5 meses sin actividad respecto a hoy 2026-09-02, consistente con "stable" en el sentido de "no en desarrollo activo")
- **servicios: agora-backend.service** — VERIFICADO (`systemctl list-unit-files` lo muestra `enabled`; `systemctl is-active` → `active`)
- **docker: []** — VERIFICADO (no se encontró ningún fichero relacionado con Docker en el repo — `find -iname "*docker*"` vacío — consistente con la prohibición explícita "NO Docker" en CLAUDE.md)
- **db: tertulia_db** — VERIFICADO (`backend/config.py:12` define `db_name: str = "tertulia_db"` como default, y el `.env` real del proyecto tiene `DB_NAME=tertulia_db`)
  - Nota al margen (no es discrepancia del campo, pero puede confundir): `.env.example` tiene `DB_NAME=agora_db`, desalineado con el `.env` real y con config.py. No afecta la verificación del campo `db:` del proyecto.md, que es correcto.
- **urls.frontend: http://seb01:5151** — VERIFICADO (`curl -sf http://seb01:5151/` → HTTP 200, servido por nginx)
- **comandos.test: make test** — VERIFICADO (target `test` existe en Makefile, depende de `test-be` y `test-fe`; no ejecutado por ser mutante/no solo-lectura)
- **comandos.deps: make install** — DISCREPANCIA (target `install` existe en Makefile, pero ejecuta `.venv/bin/pip install -r requirements.txt` referenciando `requirements.txt` en la raíz del repo, fichero que **no existe**. El fichero real está en `backend/requirements.txt`. Tal como está escrito, `make install` fallaría con `FileNotFoundError`. Valor real: el comando de deps debería usar `backend/requirements.txt`, o el Makefile necesita corrección)
- **comandos.build: make build** — VERIFICADO (target `build` existe en Makefile, ejecuta `cd frontend && npm run build`)
- **comandos.health: curl -sf http://seb01:5151/ >/dev/null** — VERIFICADO (ejecutado, exit 0 / HTTP 200)

## Cuerpo del documento

- **`docs-disenio/agora-disenio-decisiones.md`** — VERIFICADO (existe en `/data/agora/docs-disenio/`)
- **`agora-perfiles-semilla.md`** — VERIFICADO (existe en `/data/agora/docs-disenio/agora-perfiles-semilla.md`)
- **`make dev` levanta backend :8001 + frontend dev :5173** — VERIFICADO (target `dev` en Makefile arranca uvicorn en `--port 8001` y `npm run dev` con mensaje `http://localhost:5173`; no ejecutado por ser proceso persistente, solo se verificó el contenido del target)
- **⚠ "verificar el nombre exacto de la unidad: PROJECTS.md dice `agora-backend.service`"** — VERIFICADO (el nombre real de la unidad systemd activa es exactamente `agora-backend.service`, confirmado con `systemctl list-unit-files` y `systemctl is-active`. La nota de alerta en el documento ya está resuelta/correcta, se puede quitar el ⚠)

## Resumen de discrepancias a corregir en el vault

1. `comandos.deps: make install` está roto: referencia `requirements.txt` en la raíz, que no existe; el real es `backend/requirements.txt`. O se corrige el Makefile del repo, o se anota la discrepancia en el vault mientras tanto.
