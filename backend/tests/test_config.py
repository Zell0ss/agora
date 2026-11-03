# Prueba normativa fase 1, H0 (docs/fase1/PLAN.md): la variable de entorno que fija la
# unidad systemd gana al .env (D22).


def test_env_var_wins_over_dotenv(tmp_path, monkeypatch):
    (tmp_path / ".env").write_text("ANTHROPIC_API_KEY=x\nDB_USER=u\nDB_PASSWORD=p\nDB_NAME=tertulia_dev\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DB_NAME", "tertulia_db")
    from backend.config import Settings
    assert Settings().db_name == "tertulia_db"
