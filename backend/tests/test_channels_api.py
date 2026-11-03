from datetime import datetime
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient


MOCK_CHANNEL = {
    "id": 1,
    "title": "Debate SaaS",
    "mode": "debate",
    "incognito": False,
    "base_text": None,
    "created_at": datetime(2026, 6, 6, 10, 0, 0),
    "updated_at": datetime(2026, 6, 6, 10, 0, 0),
}
MOCK_ROSTER_ENTRY = {
    "profile_id": 1,
    "name": "Sócrates",
    "tipo": "tertuliano",
    "speaking_order": 0,
    "active": True,
}


@pytest.mark.asyncio
async def test_create_channel():
    from backend.main import app

    with (
        patch("backend.api.channels.insert_channel", AsyncMock(return_value=1)),
        patch("backend.api.channels.get_channel", AsyncMock(return_value=MOCK_CHANNEL)),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            resp = await ac.post("/channels", json={"title": "Debate SaaS"})
    assert resp.status_code == 201
    assert resp.json()["id"] == 1
    assert resp.json()["title"] == "Debate SaaS"


@pytest.mark.asyncio
async def test_list_channels():
    from backend.main import app

    with patch(
        "backend.api.channels.list_channels", AsyncMock(return_value=[MOCK_CHANNEL])
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            resp = await ac.get("/channels")
    assert resp.status_code == 200
    assert len(resp.json()) == 1


@pytest.mark.asyncio
async def test_get_channel():
    from backend.main import app

    with patch(
        "backend.api.channels.get_channel", AsyncMock(return_value=MOCK_CHANNEL)
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            resp = await ac.get("/channels/1")
    assert resp.status_code == 200
    assert resp.json()["title"] == "Debate SaaS"


@pytest.mark.asyncio
async def test_get_channel_not_found():
    from backend.main import app

    with patch("backend.api.channels.get_channel", AsyncMock(return_value=None)):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            resp = await ac.get("/channels/999")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_patch_channel():
    from backend.main import app

    updated = {**MOCK_CHANNEL, "title": "Nuevo título"}
    with (
        patch(
            "backend.api.channels.get_channel",
            AsyncMock(side_effect=[MOCK_CHANNEL, updated]),
        ),
        patch("backend.api.channels.update_channel", AsyncMock()),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            resp = await ac.patch("/channels/1", json={"title": "Nuevo título"})
    assert resp.status_code == 200
    assert resp.json()["title"] == "Nuevo título"


@pytest.mark.asyncio
async def test_list_roster():
    from backend.main import app

    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=MOCK_CHANNEL)),
        patch(
            "backend.api.channels.get_full_roster",
            AsyncMock(return_value=[MOCK_ROSTER_ENTRY]),
        ),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            resp = await ac.get("/channels/1/profiles")
    assert resp.status_code == 200
    assert resp.json()[0]["name"] == "Sócrates"


@pytest.mark.asyncio
async def test_add_to_roster():
    from backend.main import app

    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=MOCK_CHANNEL)),
        patch("backend.api.channels.count_active_roster", AsyncMock(return_value=0)),
        patch("backend.api.channels.add_to_roster", AsyncMock()),
        patch(
            "backend.api.channels.get_roster_entry",
            AsyncMock(return_value=MOCK_ROSTER_ENTRY),
        ),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            resp = await ac.post(
                "/channels/1/profiles", json={"profile_id": 1, "speaking_order": 0}
            )
    assert resp.status_code == 201
    assert resp.json()["profile_id"] == 1
    assert resp.json()["name"] == "Sócrates"


@pytest.mark.asyncio
async def test_add_to_roster_limit_exceeded():
    from backend.main import app

    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=MOCK_CHANNEL)),
        patch("backend.api.channels.count_active_roster", AsyncMock(return_value=3)),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            resp = await ac.post(
                "/channels/1/profiles", json={"profile_id": 4, "speaking_order": 3}
            )
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_remove_from_roster():
    from backend.main import app

    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=MOCK_CHANNEL)),
        patch(
            "backend.api.channels.get_roster_entry",
            AsyncMock(return_value=MOCK_ROSTER_ENTRY),
        ),
        patch("backend.api.channels.remove_from_roster", AsyncMock()),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            resp = await ac.delete("/channels/1/profiles/1")
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_remove_from_roster_not_found():
    from backend.main import app

    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=MOCK_CHANNEL)),
        patch("backend.api.channels.get_roster_entry", AsyncMock(return_value=None)),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            resp = await ac.delete("/channels/1/profiles/999")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_patch_roster_entry():
    from backend.main import app

    updated = {**MOCK_ROSTER_ENTRY, "speaking_order": 1}
    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=MOCK_CHANNEL)),
        patch(
            "backend.api.channels.get_roster_entry",
            AsyncMock(side_effect=[MOCK_ROSTER_ENTRY, updated]),
        ),
        patch("backend.api.channels.update_roster_entry", AsyncMock()),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            resp = await ac.patch("/channels/1/profiles/1", json={"speaking_order": 1})
    assert resp.status_code == 200
    assert resp.json()["speaking_order"] == 1


MOCK_MESSAGES = [
    {
        "id": 1,
        "role": "human",
        "profile_id": None,
        "content": "Hola",
        "cost_usd": None,
        "created_at": datetime(2026, 1, 1, 10, 0, 0),
    },
    {
        "id": 2,
        "role": "persona",
        "profile_id": 1,
        "content": "Buenos días",
        "cost_usd": 0.0001,
        "created_at": datetime(2026, 1, 1, 10, 0, 5),
    },
]


@pytest.mark.asyncio
async def test_list_channel_messages_returns_history():
    from backend.main import app

    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=MOCK_CHANNEL)),
        patch(
            "backend.api.channels.get_channel_messages",
            AsyncMock(return_value=MOCK_MESSAGES),
        ),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            resp = await ac.get("/channels/1/messages")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    assert data[0]["role"] == "human"
    assert data[1]["profile_id"] == 1


@pytest.mark.asyncio
async def test_list_channel_messages_404_unknown_channel():
    from backend.main import app

    with patch("backend.api.channels.get_channel", AsyncMock(return_value=None)):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            resp = await ac.get("/channels/99/messages")
    assert resp.status_code == 404


# --- modo reflexion ---

REFLEXION_CHANNEL = {**MOCK_CHANNEL, "id": 2, "title": "Reflexión", "mode": "reflexion"}
TERTULIANO = {"id": 1, "name": "Analista TCC", "tipo": "tertuliano"}
FACILITADOR = {"id": 10, "name": "RUIZ", "tipo": "facilitador"}


def _roster(*tipos: str) -> list[dict]:
    return [
        {**MOCK_ROSTER_ENTRY, "profile_id": i + 1, "tipo": t, "speaking_order": i}
        for i, t in enumerate(tipos)
    ]


async def _request(method: str, url: str, **kw):
    from backend.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        return await ac.request(method, url, **kw)


@pytest.mark.asyncio
async def test_create_reflexion_channel():
    with (
        patch("backend.api.channels.insert_channel", AsyncMock(return_value=2)),
        patch("backend.api.channels.get_channel", AsyncMock(return_value=REFLEXION_CHANNEL)),
    ):
        resp = await _request("POST", "/channels", json={"title": "Reflexión", "mode": "reflexion"})
    assert resp.status_code == 201
    assert resp.json()["mode"] == "reflexion"


@pytest.mark.asyncio
async def test_create_channel_unknown_mode_rejected():
    with patch("backend.api.channels.insert_channel", AsyncMock(return_value=2)) as ins:
        resp = await _request("POST", "/channels", json={"title": "x", "mode": "terapia"})
    assert 400 <= resp.status_code < 500
    ins.assert_not_called()


@pytest.mark.asyncio
async def test_add_tertuliano_to_empty_reflexion_roster():
    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=REFLEXION_CHANNEL)),
        patch("backend.api.channels.count_active_roster", AsyncMock(return_value=0)),
        patch("backend.api.channels.get_profile", AsyncMock(return_value=TERTULIANO), create=True),
        patch("backend.api.channels.add_to_roster", AsyncMock()),
        patch("backend.api.channels.get_roster_entry", AsyncMock(return_value=MOCK_ROSTER_ENTRY)),
    ):
        resp = await _request("POST", "/channels/2/profiles", json={"profile_id": 1})
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_add_facilitador_to_reflexion_rejected():
    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=REFLEXION_CHANNEL)),
        patch("backend.api.channels.count_active_roster", AsyncMock(return_value=0)),
        patch("backend.api.channels.get_profile", AsyncMock(return_value=FACILITADOR), create=True),
        patch("backend.api.channels.add_to_roster", AsyncMock()) as add,
        patch("backend.api.channels.get_roster_entry", AsyncMock(return_value=MOCK_ROSTER_ENTRY)),
    ):
        resp = await _request("POST", "/channels/2/profiles", json={"profile_id": 10})
    assert resp.status_code == 400
    assert "facilitador" in resp.json()["detail"].lower()
    add.assert_not_called()


@pytest.mark.asyncio
async def test_add_second_profile_to_reflexion_rejected():
    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=REFLEXION_CHANNEL)),
        patch("backend.api.channels.count_active_roster", AsyncMock(return_value=1)),
        patch("backend.api.channels.get_profile", AsyncMock(return_value=TERTULIANO), create=True),
        patch("backend.api.channels.add_to_roster", AsyncMock()) as add,
        patch("backend.api.channels.get_roster_entry", AsyncMock(return_value=MOCK_ROSTER_ENTRY)),
    ):
        resp = await _request("POST", "/channels/2/profiles", json={"profile_id": 2})
    assert resp.status_code == 400
    assert "reflexion" in resp.json()["detail"].lower()
    add.assert_not_called()


@pytest.mark.asyncio
async def test_reactivating_second_profile_in_reflexion_rejected():
    inactive = {**MOCK_ROSTER_ENTRY, "profile_id": 2, "active": False}
    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=REFLEXION_CHANNEL)),
        patch("backend.api.channels.get_roster_entry", AsyncMock(return_value=inactive)),
        patch("backend.api.channels.count_active_roster", AsyncMock(return_value=1)),
        patch("backend.api.channels.update_roster_entry", AsyncMock()) as upd,
    ):
        resp = await _request("PATCH", "/channels/2/profiles/2", json={"active": True})
    assert resp.status_code == 400
    upd.assert_not_called()


@pytest.mark.asyncio
async def test_debate_roster_rules_unchanged():
    # debate sigue admitiendo facilitadores y hasta 3 perfiles, sin consultar el perfil
    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=MOCK_CHANNEL)),
        patch("backend.api.channels.count_active_roster", AsyncMock(return_value=2)),
        patch("backend.api.channels.add_to_roster", AsyncMock()),
        patch("backend.api.channels.get_roster_entry", AsyncMock(return_value=MOCK_ROSTER_ENTRY)),
    ):
        resp = await _request("POST", "/channels/1/profiles", json={"profile_id": 10})
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_patch_mode_to_reflexion_with_one_tertuliano_ok():
    updated = {**MOCK_CHANNEL, "mode": "reflexion"}
    with (
        patch("backend.api.channels.get_channel", AsyncMock(side_effect=[MOCK_CHANNEL, updated])),
        patch("backend.api.channels.get_full_roster", AsyncMock(return_value=_roster("tertuliano"))),
        patch("backend.api.channels.update_channel", AsyncMock()),
    ):
        resp = await _request("PATCH", "/channels/1", json={"mode": "reflexion"})
    assert resp.status_code == 200
    assert resp.json()["mode"] == "reflexion"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "tipos",
    [("tertuliano", "tertuliano"), ("facilitador",), ("tertuliano", "tertuliano", "facilitador")],
)
async def test_patch_mode_to_reflexion_with_invalid_roster_rejected(tipos):
    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=MOCK_CHANNEL)),
        patch("backend.api.channels.get_full_roster", AsyncMock(return_value=_roster(*tipos))),
        patch("backend.api.channels.update_channel", AsyncMock()) as upd,
    ):
        resp = await _request("PATCH", "/channels/1", json={"mode": "reflexion"})
    assert resp.status_code == 400
    assert "reflexion" in resp.json()["detail"].lower()
    upd.assert_not_called()


async def _patch_active(entry_active: bool, active_count: int):
    from backend.main import app

    update = AsyncMock()
    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=MOCK_CHANNEL)),
        patch(
            "backend.api.channels.get_roster_entry",
            AsyncMock(return_value={**MOCK_ROSTER_ENTRY, "active": entry_active}),
        ),
        patch(
            "backend.api.channels.count_active_roster",
            AsyncMock(return_value=active_count),
        ),
        patch("backend.api.channels.update_roster_entry", update),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as ac:
            resp = await ac.patch("/channels/1/profiles/1", json={"active": True})
    return resp, update


@pytest.mark.asyncio
async def test_patch_reactivate_blocked_at_roster_cap():
    resp, update = await _patch_active(entry_active=False, active_count=3)
    assert resp.status_code == 400
    assert resp.json()["detail"] == "Channel already has 3 active profiles (maximum)"
    update.assert_not_awaited()


@pytest.mark.asyncio
async def test_patch_reactivate_allowed_below_cap():
    resp, update = await _patch_active(entry_active=False, active_count=2)
    assert resp.status_code == 200
    update.assert_awaited_once()


@pytest.mark.asyncio
async def test_patch_active_on_already_active_entry_at_cap_ok():
    resp, update = await _patch_active(entry_active=True, active_count=3)
    assert resp.status_code == 200
    update.assert_awaited_once()


# ── Pruebas normativas fase 1, retoque H2.1 (H2-revision.md §2.1; D21) ──────
@pytest.mark.asyncio
async def test_get_channel_cost_returns_total():
    from decimal import Decimal
    from backend.main import app

    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=MOCK_CHANNEL)),
        patch("backend.api.channels.get_total_cost_usd", AsyncMock(return_value=Decimal("0.15"))),
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            resp = await ac.get("/channels/1/cost")
    assert resp.status_code == 200
    assert resp.json() == {"total_cost_usd": "0.15"}


@pytest.mark.asyncio
async def test_get_channel_cost_404():
    from backend.main import app

    with (
        patch("backend.api.channels.get_channel", AsyncMock(return_value=None)),
        patch("backend.api.channels.get_total_cost_usd", AsyncMock()) as total,
    ):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            resp = await ac.get("/channels/999/cost")
    assert resp.status_code == 404
    total.assert_not_called()
