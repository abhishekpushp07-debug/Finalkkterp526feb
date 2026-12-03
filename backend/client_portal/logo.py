"""Client Portal pocket: the client's own logo (owner rule 2026-12-03: logo only, the colours stay SitePe's).
Owner / Super Admin set or remove it in Settings → Client Portal; the portal header shows it. Same photo storage and PNG rule as the
company logo (company_logo.as_png); an old logo file stays in storage, only the client row stops pointing at it."""
import uuid

from fastapi import HTTPException

from company_logo import MAX_BYTES, as_png
from documents.drivers import choose, driver

from .store import LIVE, actor, clients, history, need_boss, now


async def _client(cid, client_id):
    row = await clients.find_one({"company_id": cid, "id": client_id, **LIVE}, {"_id": 0, "id": 1, "name": 1, "portal.logo": 1})
    if not row:
        raise HTTPException(404, "Client company nahi mili")
    return row


def info(client):
    logo = (client.get("portal") or {}).get("logo")
    return {k: logo[k] for k in ("id", "width", "height", "size", "at")} if logo else None


async def save(user, client_id, data):
    need_boss(user)
    cid = user["company_id"]
    client = await _client(cid, client_id)
    if not data:
        raise HTTPException(400, "Logo ke liye picture chuniye")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "Logo picture 3 MB tak ki ho sakti hai")
    png, (width, height) = as_png(data)
    name = await choose()
    if not name:
        raise HTTPException(503, "Photo storage abhi jawab nahi de raha. Thodi der baad koshish kijiye")
    logo_id = str(uuid.uuid4())
    path = await driver(name).put(f"client-logos/{cid}/{client_id}/{logo_id}.png", png, "image/png")
    logo = {"id": logo_id, "driver": name, "path": path, "width": width, "height": height, "size": len(png), "at": now().isoformat()}
    await clients.update_one({"company_id": cid, "id": client_id}, {"$set": {"portal.logo": logo}})
    await history(cid, client_id, "Logo lagaya", *actor(user))
    return {"message": f"{client['name']}: logo lag gaya", "logo": info({"portal": {"logo": logo}})}


async def remove(user, client_id):
    need_boss(user)
    cid = user["company_id"]
    client = await _client(cid, client_id)
    if not info(client):
        raise HTTPException(404, "Is client ka koi logo nahi hai")
    await clients.update_one({"company_id": cid, "id": client_id}, {"$unset": {"portal.logo": ""}})
    await history(cid, client_id, "Logo hataya", *actor(user))
    return {"message": f"{client['name']}: logo hata diya", "logo": None}


async def image(cid, client_id):
    """PNG bytes, or None (no logo, or the storage does not answer: the portal then shows the name only)."""
    row = await clients.find_one({"company_id": cid, "id": client_id, **LIVE}, {"_id": 0, "portal.logo": 1})
    logo = ((row or {}).get("portal") or {}).get("logo")
    if not logo:
        return None
    try:
        return await driver(logo["driver"]).get(logo["path"])
    except HTTPException:
        return None
