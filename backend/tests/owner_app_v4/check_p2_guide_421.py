"""Guide 4.2.1 (ST7301 read only + in-process): the zip has every form's Jaanch example and the new page; an incomplete guide is never zipped:
the server says what is missing (503) and to try again."""
import io
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

import probe

sys.path.insert(0, "/app/backend")
from fastapi import HTTPException  # noqa: E402

from owner_app import guide_zip  # noqa: E402

BAD = []


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


r = probe.get("ST7301", "/api/owner-app-links/guide")
ok(r.status_code == 200 and r.headers.get("content-type") == "application/zip", f"guide zip ({r.status_code})")
z = zipfile.ZipFile(io.BytesIO(r.content))
root = "dharm-app-guide-4.2.1/"
names = set(z.namelist())
ok(all(f"{root}samples/create.{k}.jaanch.json" in names for k in guide_zip.FORMS), "all 13 forms have a Jaanch example in the zip")
ok(f"{root}11-CHANGES-4.2.1.md" in names and f"{root}samples/check-register.nothing-to-compare.json" in names, "the 4.2.1 page and the nothing-to-compare sample")
for k in guide_zip.FORMS:
    body = json.loads(z.read(f"{root}samples/create.{k}.jaanch.json"))
    a = body.get("answer", body)   # 4.0's daily-kharch sample is the bare answer
    if not (a.get("ok") or a.get("warning")):
        BAD.append(f"{k} sample is not a filled Jaanch")
ok(not [b for b in BAD if "sample" in b], "every Jaanch example is a filled answer (ok)")
start = z.read(f"{root}START-HERE.md").decode()
ok("11-CHANGES-4.2.1.md" in start and "**4.2.1**" in start, "START-HERE points to 4.2.1")
ok(not guide_zip.missing(), "the server's own completeness check passes")

copy = Path(tempfile.mkdtemp()) / "owner-app"
shutil.copytree(guide_zip.GUIDE, copy)
(copy / "samples" / "create.fee.jaanch.json").unlink()
real = guide_zip.GUIDE
guide_zip.GUIDE = copy
try:
    guide_zip.guide_zip()
    ok(False, "an incomplete guide is refused")
except HTTPException as stop:
    print(stop.status_code, stop.detail)
    ok(stop.status_code == 503 and "create.fee.jaanch.json" in stop.detail and "Try again" in stop.detail, "incomplete guide: 503 naming the missing file + try again")
finally:
    guide_zip.GUIDE = real
    shutil.rmtree(copy.parent)
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
