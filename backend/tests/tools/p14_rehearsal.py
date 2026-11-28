"""Pocket 14 rehearsal helper (throwaway company ST7301 only): leaves archived TEST photos on the screen.

Makes one TEST challan dated 130 days ago on its own site "TEST P14 Screen Site" (no test ever makes this site inactive, so
its photos stay) with two TEST photos and one TEST PDF, sets the upload time of these three files back 130 days, adds one
photo uploaded today, then runs the archive night for ST7301. Nothing is deleted except the working copies of the photos
that were moved. Usage: python tests/tools/p14_rehearsal.py"""
import asyncio
import hashlib
import io
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

import httpx
from PIL import Image, ImageDraw

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv(".env")
import photo_archive as pa  # noqa: E402
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402

NAME, CODE, PROJECT = "TEST P14 Screen Site", "P14SC", "65302c63-cd5f-47d5-b838-6a5197e52d2f"
PARTY, ITEM = "7fd2ea6c-5663-41f6-bca9-df93fdd64c14", "ff4dd763-09a7-449a-8008-06961232be1b"
TAG = uuid.uuid4().hex[:6]


def picture(text):
    image = Image.new("RGB", (900, 600), (236, 253, 245))
    draw = ImageDraw.Draw(image)
    for y in range(0, 600, 40):
        draw.line([(0, y), (900, y)], fill=(167, 243, 208))
    draw.text((40, 40), text, fill=(15, 23, 42))
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue() + os.urandom(8)   # every run its own fingerprint


async def main():
    company = await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1})
    cid = company["id"]
    user = await raw_db.users.find_one({"company_id": cid, "phone": "9111107301"}, {"_id": 0})
    heads = {"Authorization": "Bearer " + create_access_token({"user_id": user["id"], "company_id": cid, "pv": user.get("pin_version", 0)})}
    day = str((datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date() - timedelta(days=130))
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=300, headers=heads) as app:
        site = await raw_db.sites.find_one({"company_id": cid, "name": NAME}, {"_id": 0, "id": 1, "status": 1})
        if not site:
            (await app.post("/api/sites", json={"project_id": PROJECT, "name": NAME, "code": CODE})).raise_for_status()
            site = await raw_db.sites.find_one({"company_id": cid, "name": NAME}, {"_id": 0, "id": 1, "status": 1})
        if site["status"] != "active":
            raise SystemExit(f'REFUSED: site "{NAME}" is not active')
        made = await app.post("/api/challans", json={
            "challan_date": day, "site_id": site["id"], "party_id": PARTY, "party_type": "supplier", "company_challan_no": f"P14-SCREEN-{TAG}",
            "vehicle_no": "UP32 TS 1414", "remarks": f"TEST P14 archive screen rehearsal {TAG}", "grand_total": 100,
            "line_items": [{"item_id": ITEM, "item_name": "TEST P10 Cement", "unit": "bag", "quantity": 1, "rate": 100, "amount": 100}]})
        made.raise_for_status()
        challan = made.json()["challan"]
        files = [(f"TEST p14 screen one {TAG}.png", picture(f"TEST P14 archive photo one {TAG}"), "image/png"),
                 (f"TEST p14 screen two {TAG}.png", picture(f"TEST P14 archive photo two {TAG}"), "image/png"),
                 (f"TEST p14 screen paper {TAG}.pdf", b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n" + os.urandom(32), "application/pdf")]
        ids = []
        for name, data, kind in files:
            begun = (await app.post(f"/api/documents/entries/challans/{challan['id']}/uploads", json={
                "file_name": name, "size": len(data), "content_type": kind, "sha256": hashlib.sha256(data).hexdigest()})).json()
            for index in range(begun["total_chunks"]):
                part = data[index * begun["chunk_size"]:(index + 1) * begun["chunk_size"]]
                (await app.put(f"/api/documents/uploads/{begun['upload_id']}/chunks/{index}", content=part)).raise_for_status()
            done = await app.post(f"/api/documents/uploads/{begun['upload_id']}/complete")
            done.raise_for_status()
            ids.append(done.json()["file"]["id"])
        fresh = files[0][0].replace("one", "fresh")
        begun = (await app.post(f"/api/documents/entries/challans/{challan['id']}/uploads", json={
            "file_name": fresh, "size": len(files[0][1]) + 4, "content_type": "image/png",
            "sha256": hashlib.sha256(files[0][1] + b"1234").hexdigest()})).json()
        (await app.put(f"/api/documents/uploads/{begun['upload_id']}/chunks/0", content=files[0][1] + b"1234")).raise_for_status()
        (await app.post(f"/api/documents/uploads/{begun['upload_id']}/complete")).raise_for_status()   # a photo added today: stays on the working shelf
    stamp = (datetime.now(timezone.utc) - timedelta(days=130)).isoformat()
    await raw_db.uploaded_files.update_many({"company_id": cid, "id": {"$in": ids}}, {"$set": {"uploaded_at": stamp}})
    result = await pa.night(company_id=cid)
    run = result["companies"][0]
    print("challan:", challan.get("challan_no"), challan["id"], "dated", day)
    print("night: test passed", run["test_passed"], "| moved", run["moved"], "| kept", run["kept_count"], "| twice", run["twice"])
    async for row in raw_db.uploaded_files.find({"company_id": cid, "entity_id": challan["id"]}, {"_id": 0, "original_name": 1, "driver": 1}):
        print(" ", row["driver"], "·", row["original_name"])


asyncio.run(main())
