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


# Prueba normativa fase 1, H2 (D21)
def test_init_sql_tiene_llm_usage():
    sql = INIT_SQL.read_text()
    assert "CREATE TABLE IF NOT EXISTS llm_usage" in sql
    assert re.search(r"kind\s+ENUM\('compresion','sintesis'\)", sql)


def test_migracion_002_coincide_con_init_sql():
    # Regresión: la tabla de la migración y la de init.sql deben ser la misma.
    mig = (INIT_SQL.parent / "migrations" / "002_llm_usage.sql").read_text()
    def tabla(sql):
        m = re.search(r"CREATE TABLE IF NOT EXISTS llm_usage \(.*?\) ENGINE[^;]*;", sql, re.S)
        assert m
        return " ".join(m.group(0).split())
    assert tabla(mig) == tabla(INIT_SQL.read_text())
