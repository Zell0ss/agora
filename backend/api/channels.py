from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from backend.db.queries.messages import get_channel_messages, get_total_cost_usd
from backend.db.queries.profiles import get_profile
from backend.db.queries.channels import (
    add_to_roster,
    count_active_roster,
    delete_channel,
    delete_synthesis_cache,
    get_channel,
    get_full_roster,
    get_roster_entry,
    insert_channel,
    list_channels,
    remove_from_roster,
    update_channel,
    update_roster_entry,
)
from backend.schemas.models import (
    ChannelIn,
    ChannelOut,
    ChannelPatch,
    MessageOut,
    RosterAddIn,
    RosterEntry,
    RosterPatch,
)

router = APIRouter(prefix="/channels", tags=["channels"])

_MSG_REFLEXION_NO_FACILITADOR = (
    "Un canal reflexion no admite facilitadores: solo un tertuliano"
)
_MSG_REFLEXION_ONE_PROFILE = "Un canal reflexion admite un único perfil en el roster"


def _reflexion_roster_error(roster: list[dict]) -> str | None:
    """Mensaje de error si el roster activo no vale para un canal reflexion."""
    if any(p["tipo"] == "facilitador" for p in roster):
        return _MSG_REFLEXION_NO_FACILITADOR
    if len(roster) > 1:
        return _MSG_REFLEXION_ONE_PROFILE
    return None


@router.get("", response_model=list[ChannelOut])
async def list_channels_endpoint():
    return await list_channels()


@router.post("", response_model=ChannelOut, status_code=201)
async def create_channel(body: ChannelIn):
    channel_id = await insert_channel(
        title=body.title,
        mode=body.mode,
        incognito=body.incognito,
        base_text=body.base_text,
    )
    return await get_channel(channel_id)


@router.get("/{channel_id}", response_model=ChannelOut)
async def get_channel_endpoint(channel_id: int):
    channel = await get_channel(channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail=f"Channel {channel_id} not found")
    return channel


@router.patch("/{channel_id}", response_model=ChannelOut)
async def patch_channel(channel_id: int, body: ChannelPatch):
    channel = await get_channel(channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail=f"Channel {channel_id} not found")
    fields = body.model_dump(exclude_none=True)
    if fields.get("mode") == "reflexion" and channel["mode"] != "reflexion":
        error = _reflexion_roster_error(await get_full_roster(channel_id))
        if error:
            raise HTTPException(status_code=400, detail=error)
    if "base_text" in fields:
        await delete_synthesis_cache(channel_id)
    await update_channel(channel_id, fields)
    return await get_channel(channel_id)


@router.delete("/{channel_id}", status_code=204)
async def delete_channel_endpoint(channel_id: int):
    channel = await get_channel(channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail=f"Channel {channel_id} not found")
    await delete_channel(channel_id)
    return Response(status_code=204)


@router.get("/{channel_id}/messages", response_model=list[MessageOut])
async def list_channel_messages(channel_id: int):
    channel = await get_channel(channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail=f"Channel {channel_id} not found")
    return await get_channel_messages(channel_id)


@router.get("/{channel_id}/cost")
async def get_channel_cost(channel_id: int) -> dict[str, str]:
    # D21: total del canal con la fontanería (compresión y síntesis), para cargarlo en la UI.
    # Endpoint propio y no un campo de ChannelOut: en la lista serían N consultas.
    if not await get_channel(channel_id):
        raise HTTPException(status_code=404, detail=f"Channel {channel_id} not found")
    total = await get_total_cost_usd(channel_id)
    return {"total_cost_usd": str(total)}


@router.get("/{channel_id}/profiles", response_model=list[RosterEntry])
async def list_roster(channel_id: int):
    channel = await get_channel(channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail=f"Channel {channel_id} not found")
    return await get_full_roster(channel_id)


async def ensure_roster_capacity(channel_id: int) -> None:
    """Rechaza un 4.º perfil activo. Compartido por alta y reactivación (PATCH)."""
    if await count_active_roster(channel_id) >= 3:
        raise HTTPException(
            status_code=400, detail="Channel already has 3 active profiles (maximum)"
        )


@router.post("/{channel_id}/profiles", response_model=RosterEntry, status_code=201)
async def add_profile_to_channel(channel_id: int, body: RosterAddIn):
    channel = await get_channel(channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail=f"Channel {channel_id} not found")
    active_count = await count_active_roster(channel_id)
    if channel["mode"] == "reflexion":
        profile = await get_profile(body.profile_id)
        if not profile:
            raise HTTPException(
                status_code=404, detail=f"Profile {body.profile_id} not found"
            )
        if profile["tipo"] == "facilitador":
            raise HTTPException(status_code=400, detail=_MSG_REFLEXION_NO_FACILITADOR)
        if active_count >= 1:
            raise HTTPException(status_code=400, detail=_MSG_REFLEXION_ONE_PROFILE)
    await ensure_roster_capacity(channel_id)
    await add_to_roster(
        channel_id=channel_id,
        profile_id=body.profile_id,
        speaking_order=body.speaking_order,
    )
    return await get_roster_entry(channel_id, body.profile_id)


@router.delete("/{channel_id}/profiles/{profile_id}", status_code=204)
async def remove_profile_from_channel(channel_id: int, profile_id: int):
    channel = await get_channel(channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail=f"Channel {channel_id} not found")
    entry = await get_roster_entry(channel_id, profile_id)
    if not entry:
        raise HTTPException(
            status_code=404, detail=f"Profile {profile_id} not in channel {channel_id}"
        )
    await remove_from_roster(channel_id, profile_id)
    return Response(status_code=204)


@router.patch("/{channel_id}/profiles/{profile_id}", response_model=RosterEntry)
async def patch_roster_entry(channel_id: int, profile_id: int, body: RosterPatch):
    channel = await get_channel(channel_id)
    if not channel:
        raise HTTPException(status_code=404, detail=f"Channel {channel_id} not found")
    entry = await get_roster_entry(channel_id, profile_id)
    if not entry:
        raise HTTPException(
            status_code=404, detail=f"Profile {profile_id} not in channel {channel_id}"
        )
    fields = body.model_dump(exclude_none=True)
    # Reactivar un perfil no puede saltarse la regla de un único perfil activo.
    if (
        channel["mode"] == "reflexion"
        and fields.get("active") is True
        and not entry["active"]
    ):
        if entry["tipo"] == "facilitador":
            raise HTTPException(status_code=400, detail=_MSG_REFLEXION_NO_FACILITADOR)
        if await count_active_roster(channel_id) >= 1:
            raise HTTPException(status_code=400, detail=_MSG_REFLEXION_ONE_PROFILE)
    # Reactivar también cuenta contra el tope de 3, en todos los modos.
    if fields.get("active") is True and not entry["active"]:
        await ensure_roster_capacity(channel_id)
    await update_roster_entry(channel_id, profile_id, fields)
    return await get_roster_entry(channel_id, profile_id)
