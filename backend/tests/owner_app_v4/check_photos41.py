"""Pipeline 4.1 Pocket 2: photos by the Create right, ST7301 TEST challan CH00354 (no photos before): a CREATE-ONLY person adds 8 photos,
then the 9th and 10th, then two phones start the 11th and 12th together (both started before either finishes): exactly 10 stay.
Without the View right the person sees the count + only his own photos; the owner sees all."""
import asyncio
import hashlib
import io
import sys

from PIL import Image

import probe
CO = "9ed56e3c-bd67-4e26-a74e-b29600c5c4b5"   # TEST v41 Create Only (make_create_only.py)

ENTRY = sys.argv[1] if len(sys.argv) > 1 else "56639853-c842-4d0a-b4e3-72786627459f"
DOOR = "/api/owner-app/v1"
BASE = f"{DOOR}/photos/challan/{ENTRY}"


def png(seed):
    img = Image.new("RGB", (40, 30), ((seed * 41) % 255, (seed * 83) % 255, (seed * 29 + 7) % 255))
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def begin(data, name, who=CO):
    return probe.post("ST7301", BASE, {"file_name": name, "size": len(data), "content_type": "image/png", "sha256": hashlib.sha256(data).hexdigest()}, who)


def finish(started, data, who=CO):
    s = started.json()
    for i in range(s["total_chunks"]):
        assert probe.raw_put("ST7301", f"{DOOR}/photos/uploads/{s['upload_id']}/{i}", data[i * s["chunk_size"]:(i + 1) * s["chunk_size"]], who).status_code == 200
    return probe.post("ST7301", f"{DOOR}/photos/uploads/{s['upload_id']}/complete", None, who)


async def race(seeds):
    started = [begin(png(s), f"test-v41-{s}.png") for s in seeds]
    print("race starts", [r.status_code for r in started])
    done = await asyncio.gather(*[asyncio.to_thread(finish, r, png(s)) for r, s in zip(started, seeds) if r.status_code == 200])
    return [d.status_code for d in done]


before = probe.get("ST7301", BASE, CO).json()
print("before", before["count"], before["all"], before["can_add"], before.get("note"))
FIRST = int(sys.argv[2]) if len(sys.argv) > 2 else 8   # 9: the race is the 10th + 11th photo
for seed in range(before["count"], FIRST):
    r = begin(png(seed), f"test-v41-{seed}.png")
    print(seed, r.status_code, finish(r, png(seed)).status_code if r.status_code == 200 else r.text[:120])
print("next two together", asyncio.run(race([FIRST, FIRST + 1])))
print("two more together", asyncio.run(race([FIRST + 2, FIRST + 3])))
mine = probe.get("ST7301", BASE, CO).json()
owner = probe.get("ST7301", BASE).json()
thumb = probe.get("ST7301", DOOR + mine["photos"][0]["thumb"], CO) if mine["photos"] else None
other = probe.get("ST7301", DOOR + f"{BASE}/not-mine/thumb", CO)
print("create-only", mine["count"], mine["all"], len(mine["photos"]), mine["can_add"], mine.get("note"), "thumb", thumb and thumb.status_code, thumb and thumb.headers.get("content-type"))
print("owner", owner["count"], owner["all"], len(owner["photos"]), "not-mine", other.status_code)
ok = mine["count"] == 10 and owner["count"] == 10 and not mine["all"] and thumb is not None and thumb.status_code == 200 and other.status_code == 404
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
