"""Photos through the door on the WA2606 test Daily Kharch (EXP00042): parts, complete, list, thumb; the same photo again = duplicate;
the 11th photo is refused (10 per entry from the app)."""
import hashlib
import io
import sys

from PIL import Image

import probe

ENTRY = sys.argv[1] if len(sys.argv) > 1 else "585c04b5-4425-482a-aef8-9f8e7d852c00"
DOOR = "/api/owner-app/v1"


def jpeg(seed):
    img = Image.new("RGB", (64, 48), ((seed * 37) % 255, (seed * 91) % 255, (seed * 53) % 255))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=70)
    return out.getvalue()


def send(data, name):
    start = probe.post("WA2606", f"{DOOR}/photos/daily-kharch/{ENTRY}", {"file_name": name, "size": len(data), "content_type": "image/jpeg",
                                                                          "sha256": hashlib.sha256(data).hexdigest()})
    if start.status_code != 200:
        return start.status_code, start.json()
    s = start.json()
    if s.get("duplicate"):
        return 200, {"duplicate": True}
    for i in range(s["total_chunks"]):
        part = data[i * s["chunk_size"]:(i + 1) * s["chunk_size"]]
        r = probe.raw_put("WA2606", f"{DOOR}/photos/uploads/{s['upload_id']}/{i}", part)
        assert r.status_code == 200, r.text
    done = probe.post("WA2606", f"{DOOR}/photos/uploads/{s['upload_id']}/complete", None)
    return done.status_code, done.json()


before = probe.get("WA2606", f"{DOOR}/photos/daily-kharch/{ENTRY}").json()
print("before", before["count"], before["can_add"], before.get("storage_ready"), before.get("note"))
results = [send(jpeg(i), f"test-v4-{i}.jpg") for i in range(before["count"], 11)]
for status, out in results:
    print(status, str(out)[:160])
again = send(jpeg(0), "test-v4-0.jpg")
after = probe.get("WA2606", f"{DOOR}/photos/daily-kharch/{ENTRY}").json()
thumb = probe.get("WA2606", DOOR + after["photos"][0]["thumb"])
print("again", again[0], str(again[1])[:120])
print("after", after["count"], after["can_add"], after.get("note"), "thumb", thumb.status_code, thumb.headers.get("content-type"), len(thumb.content))
ok = after["count"] == 10 and results[-1][0] == 409 and thumb.status_code == 200
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
