#!/usr/bin/env bash
# Crea o pone al día la BD de desarrollo de Agora (D22). Idempotente.
#
#   scripts/crear_bd_dev.sh [bd_destino]      # por defecto: tertulia_dev
#
# - Credenciales: el .env de la raíz del repo donde vive este script (DB_USER, DB_PASSWORD, DB_HOST).
# - Esquema: backend/db/init.sql y luego backend/db/migrations/*.sql en orden (deben ser idempotentes).
# - Datos: copia SOLO la tabla profiles de tertulia_db (lectura). Nunca canales ni mensajes.
#   Los perfiles se sustituyen por id (REPLACE); un perfil creado solo en dev con un id que
#   luego exista en producción quedará sobrescrito.
# - Se niega a escribir en tertulia_db.
set -euo pipefail

SRC_DB="tertulia_db"
DST_DB="${1:-tertulia_dev}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ "$DST_DB" == "$SRC_DB" ]]; then
  echo "ERROR: el destino no puede ser $SRC_DB (producción)." >&2
  exit 1
fi
if [[ ! "$DST_DB" =~ ^[A-Za-z0-9_]+$ ]]; then
  echo "ERROR: nombre de BD no válido: $DST_DB" >&2
  exit 1
fi

ENV_FILE="$ROOT/.env"
[[ -f "$ENV_FILE" ]] || { echo "ERROR: falta $ENV_FILE" >&2; exit 1; }
# Solo las claves de BD; no se ejecuta el .env entero.
DB_USER="$(grep -E '^DB_USER=' "$ENV_FILE" | cut -d= -f2-)"
DB_HOST="$(grep -E '^DB_HOST=' "$ENV_FILE" | cut -d= -f2- || true)"
export MYSQL_PWD="$(grep -E '^DB_PASSWORD=' "$ENV_FILE" | cut -d= -f2-)"
DB_HOST="${DB_HOST:-localhost}"

sql() { mariadb -u"$DB_USER" -h "$DB_HOST" "$@"; }

echo "→ Creando $DST_DB si no existe"
sql -e "CREATE DATABASE IF NOT EXISTS \`$DST_DB\` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
        GRANT ALL PRIVILEGES ON \`$DST_DB\`.* TO '$DB_USER'@'localhost';"

echo "→ Esquema: init.sql"
sql "$DST_DB" < "$ROOT/backend/db/init.sql"

for m in "$ROOT"/backend/db/migrations/*.sql; do
  [[ -e "$m" ]] || continue
  echo "→ Migración: $(basename "$m")"
  sql "$DST_DB" < "$m"
done

echo "→ Copiando profiles de $SRC_DB (solo datos)"
# FOREIGN_KEY_CHECKS=0: REPLACE borra y reinserta la fila con el mismo id; channel_profiles
# (ON DELETE RESTRICT) lo impediría aunque las referencias sigan siendo válidas.
{
  echo "SET FOREIGN_KEY_CHECKS=0;"
  mariadb-dump -u"$DB_USER" -h "$DB_HOST" --no-create-info --replace --skip-triggers \
    --single-transaction "$SRC_DB" profiles
  echo "SET FOREIGN_KEY_CHECKS=1;"
} | sql "$DST_DB"

echo "→ Hecho:"
sql "$DST_DB" -e "SELECT COUNT(*) AS perfiles FROM profiles;
                  SELECT COUNT(*) AS canales FROM channels;"
