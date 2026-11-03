# Pruebas de las queries de coste con el cursor de BD simulado (no hay BD de test).
from contextlib import asynccontextmanager
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _fake_get_db(rows: list[dict]):
    cur = MagicMock()
    cur.execute = AsyncMock()
    cur.fetchone = AsyncMock(side_effect=rows)

    @asynccontextmanager
    async def get_db():
        yield cur

    return get_db, cur


# Prueba normativa fase 1, H2 (D21)
@pytest.mark.asyncio
async def test_total_suma_mensajes_y_utilidad():
    from backend.db.queries.messages import get_total_cost_usd

    get_db, cur = _fake_get_db([{"total": Decimal("0.10")}, {"total": Decimal("0.05")}])
    with patch("backend.db.queries.messages.get_db", get_db):
        assert await get_total_cost_usd(3) == Decimal("0.15")
    sqls = " ".join(c.args[0] for c in cur.execute.call_args_list)
    assert "FROM messages" in sqls and "FROM llm_usage" in sqls
    assert sqls.count("COALESCE") == 2

    # Canal sin filas en llm_usage: COALESCE devuelve 0 y el total es solo el de mensajes.
    get_db, _ = _fake_get_db([{"total": Decimal("0.10")}, {"total": 0}])
    with patch("backend.db.queries.messages.get_db", get_db):
        assert await get_total_cost_usd(3) == Decimal("0.10")


@pytest.mark.asyncio
async def test_insert_llm_usage_inserta_la_fila():
    from backend.db.queries.messages import insert_llm_usage

    get_db, cur = _fake_get_db([])
    with patch("backend.db.queries.messages.get_db", get_db):
        await insert_llm_usage(channel_id=3, kind="sintesis", model="m",
                               tokens_in=10, tokens_out=5, cost_usd=Decimal("0.01"))
    sql, params = cur.execute.call_args.args
    assert "INSERT INTO llm_usage" in sql
    assert params == (3, "sintesis", "m", 10, 5, Decimal("0.01"))
