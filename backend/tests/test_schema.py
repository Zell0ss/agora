import re
from pathlib import Path

INIT_SQL = Path(__file__).resolve().parents[1] / "db" / "init.sql"


def test_init_sql_channel_mode_enum_includes_all_modes():
    # No hay BD de test: se comprueba el DDL. Las BDs ya creadas necesitan ALTER a mano.
    sql = INIT_SQL.read_text()
    match = re.search(r"mode\s+ENUM\(([^)]*)\)", sql)
    assert match, "no se encontró la columna channels.mode"
    modes = set(re.findall(r"'([^']+)'", match.group(1)))
    assert modes == {"debate", "critica", "reflexion"}
