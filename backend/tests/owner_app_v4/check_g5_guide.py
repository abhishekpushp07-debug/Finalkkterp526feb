"""Guide 5.0 (in-process, reads only): the book is whole, every page has its 8 parts in order with a phone + laptop screenshot, the zip carries it,
a missing screenshot or app-look picture stops the download, no phone / account number is in it, and /version says 5.6.0 (book 5.6). Run: python check_g5_guide.py"""
import io
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, "/app/backend")
from owner_app import GUIDE_VERSION, guide_zip  # noqa: E402

BAD = []
ROOT = Path("/app/docs/owner-app/guide-5")


def ok(cond, label, *info):
    print("PASS" if cond else "FAIL", label, *([str(x)[:200] for x in info] if not cond else []))
    if not cond:
        BAD.append(label)


ok(GUIDE_VERSION == "5.6.0" and guide_zip.BOOK == "5.6", "guide version 5.6.0, book 5.6", GUIDE_VERSION)
ok(guide_zip.missing() == [], "the whole guide is on the server", guide_zip.missing()[:5])
pages = re.findall(r"\]\((pages/[^)]+\.md)\)", (ROOT / f"GUIDE-{guide_zip.BOOK}.md").read_text())
ok(len(pages) >= 90, "book lists every report / book / master page", len(pages))
order = ["## 1. Kahan hai", "## 2. Mission", "## 3. Intention", "## 4. Screenshots", "## 5. Definitions", "## 6. Example", "## 7. Rules", "## 8. Checklist"]
wrong = [p for p in pages if [m for m in order if m in (ROOT / p).read_text()] != order or
         [(ROOT / p).read_text().index(m) for m in order] != sorted((ROOT / p).read_text().index(m) for m in order)]
ok(not wrong, "every page: the 8 parts, in order", wrong[:3])
no_look = [p for p in pages if not re.search(r"\]\(\.\./looks/[^)]+\.jpg\)", (ROOT / p).read_text())]
ok(not no_look, "every page: its app-look picture (how it should look on the phone)", no_look[:3])
ok(not [p for p in pages if "pending-" in p], "no page waits for the pipeline any more (all 19 missing reports built)")
home = json.loads((ROOT / "data" / "reports.json").read_text())
ok(len([r for r in home if r["home"]]) == 35 and [r["n"] for r in home if r["home"]] == list(range(1, 36)), "all 35 Home lines, in the Owner's order")
masters = json.loads((ROOT / "data" / "masters.json").read_text())["owner"]["masters"]
ok(len(masters) == 17 and all((ROOT / "pages").glob(f"*-master-{m['key']}.md") for m in masters), "a page for each of the 17 masters")
ex = [p for p in pages if "₹" not in (ROOT / p).read_text() and "master-" not in p and "pending-" not in p]
ok(len(ex) <= len(pages) // 5, "worked examples carry rupee figures (a few reports are counts / empty in the test company)", len(ex), ex[:6])
score = json.loads((ROOT / "data" / "scorecard.json").read_text())
ok(len(score) == 20 and all({"parameter", "target", "today", "evidence"} <= set(s) for s in score), "20 parameters with today's score and evidence")
text = "\n".join((ROOT / p).read_text() for p in pages) + (ROOT / "data" / "reports.json").read_text() + (ROOT / "data" / "masters.json").read_text()
ok(not re.search(r"(?<![\w-])[6-9]\d{9}(?![\w-])", text), "no phone number in the book", re.findall(r"(?<![\w-])[6-9]\d{9}(?![\w-])", text)[:3])
pdf = (ROOT / f"DHARM-GUIDE-{guide_zip.BOOK}.pdf").read_bytes()
ok(pdf[:5] == b"%PDF-" and len(re.findall(rb"/Type\s*/Page[^s]", pdf)) >= 100, "illustrated PDF with every page", len(re.findall(rb"/Type\s*/Page[^s]", pdf)))

data = guide_zip.guide_zip()
names = zipfile.ZipFile(io.BytesIO(data)).namelist()
root = f"dharm-app-guide-{GUIDE_VERSION}/"
ok(f"{root}guide-5/DHARM-GUIDE-5.6.pdf" in names and f"{root}19-CHANGES-5.6.md" in names and not [n for n in names if re.search(r"GUIDE-5\.[0-5]\.", n)]
   and all(f"{root}guide-5/{p}" in names for p in pages), "zip carries the 5.6 PDF (not an old 5.0-5.5 book), the 5.6 changes and every page")
ok(len([n for n in names if n.startswith(f"{root}samples/aur/") and n.endswith(".json")]) == 30, "zip carries the 30 Aur kaam samples")
ok(len([n for n in names if "/guide-5/looks/" in n]) == len(pages), "zip carries one app-look picture per page", len([n for n in names if "/guide-5/looks/" in n]), len(pages))
start = zipfile.ZipFile(io.BytesIO(data)).read(f"{root}START-HERE.md").decode()
ok("DHARM-GUIDE-5.6.pdf" in start and "Phase gate" in start and "19-CHANGES-5.6.md" in start, "START-HERE opens with the 5.6 book and the phase gate")

shot = next((ROOT / "shots").glob("master-unit-phone.jpg"))
hidden = shot.with_suffix(".hold")
shot.rename(hidden)
try:
    gone = guide_zip.missing()
    try:
        guide_zip.guide_zip()
        refused = False
    except Exception as error:  # noqa: BLE001
        refused = getattr(error, "status_code", None) == 503 and "not complete" in str(error.detail)
    ok(any("master-unit-phone.jpg" in g for g in gone) and refused, "one missing screenshot: the download is refused (503) and names it", gone[:3])
finally:
    hidden.rename(shot)
ok(guide_zip.missing() == [], "screenshot back: whole again")
look = ROOT / "looks" / "master-unit.jpg"
held = look.with_suffix(".hold")
look.rename(held)
try:
    gone = guide_zip.missing()
    try:
        guide_zip.guide_zip()
        refused = False
    except Exception as error:  # noqa: BLE001
        refused = getattr(error, "status_code", None) == 503
    ok(any("looks/master-unit.jpg" in g for g in gone) and refused, "one missing app-look picture: the download is refused (503) and names it", gone[:3])
finally:
    held.rename(look)
ok(guide_zip.missing() == [], "app-look picture back: whole again")
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
