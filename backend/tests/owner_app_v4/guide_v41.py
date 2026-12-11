"""Guide 4.1 (read only, ST7301 / WA2606): refreshes the register Report checks (04-MILAAN.md, check-results.json) and the v4 samples,
and writes the 4.1 samples: create-only lists, photos as create-only and as owner, Checking list with filters and one entry, a register row
with its entry link, the entry page, and a Report check with the screen's filters. Prints each sample's keys for 08-CHANGES-4.1.md."""
import json
import sys
from pathlib import Path

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tools")

import guide_v4_proof as v4  # noqa: E402
import owner_app_guide as guide  # noqa: E402
import probe  # noqa: E402

DOOR, OUT = "/api/owner-app/v1", Path("/app/docs/owner-app")
CO = "9ed56e3c-bd67-4e26-a74e-b29600c5c4b5"   # TEST v41 Create Only (ST7301)
CHALLAN = "56639853-c842-4d0a-b4e3-72786627459f"   # ST7301 TEST challan with 10 photos (check_photos41.py)


def write(name: str, body: dict) -> None:
    (OUT / "samples" / f"{name}.json").write_text(guide.clean(json.dumps(guide.trim(body, 6), indent=1, ensure_ascii=False)) + "\n")
    print(name, sorted(body) if isinstance(body, dict) else type(body).__name__)


def samples() -> None:
    write("create-only.bill.bill_types", probe.get("ST7301", f"{DOOR}/create/bill/options/bill_types", CO).json())
    write("create-only.p2-receipt.deals", probe.get("ST7301", f"{DOOR}/create/p2-receipt/options/deals", CO).json())
    write("create-only.govt-receipt.site_gst", probe.get("ST7301", f"{DOOR}/create/govt-receipt/options/site_gst?site_id=e8ec7440-5346-496d-a6f7-c0041f8aebd3", CO).json())
    write("photos.create-only", probe.get("ST7301", f"{DOOR}/photos/challan/{CHALLAN}", CO).json())
    write("photos.owner", probe.get("ST7301", f"{DOOR}/photos/challan/{CHALLAN}").json())
    listing = probe.get("WA2606", f"{DOOR}/checking?status=unchecked&limit=3").json()
    write("checking-list.filtered", listing)
    first = listing["entries"][0]
    write("checking-entry", probe.get("WA2606", f"{DOOR}/checking/{first['module']}/{first['id']}").json())
    bills = probe.get("ST7301", f"{DOOR}/reports/register.bills?limit=3").json()
    write("register.bills", bills)
    row = next(r for blk in bills["blocks"] if blk.get("type") == "table" for r in blk["rows"] if r.get("_open"))
    write("entry.bills", probe.get("ST7301", DOOR + row["_open"]["path"]).json())
    write("check-register.bills.filtered", probe.get("ST7301", f"{DOOR}/check/register.bills?checked=unchecked&offset=0&limit=20").json())
    cat = probe.get("ST7301", f"{DOOR}/catalog").json()
    write("catalog.home-checking", {"home_35": next(r for g in cat["home"] for r in g["reports"] if r.get("flow") == "checking")})


if __name__ == "__main__":
    v4.samples()
    samples()
    print("FARQ / not run:", v4.proof())
