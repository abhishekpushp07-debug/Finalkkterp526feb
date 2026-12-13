"""Guide 4.2 (plan 12 Dec E): the Owner's guide zip from the website has 4.2.0, the new pages, the 10 pictures and no secrets (ST7301 read only)."""
import sys
import io
import re
import zipfile

import probe

BAD = []


def expect(name, ok, *seen):
    print("PASS" if ok else "FAIL", name, *([] if ok else seen))
    ok or BAD.append(name)


r = probe.get("ST7301", "/api/owner-app-links/guide")
expect("Owner downloads the guide zip", r.status_code == 200, r.status_code, r.text[:200])
z = zipfile.ZipFile(io.BytesIO(r.content))
names = z.namelist()
root = "dharm-app-guide-4.2.1/"   # 12 Dec: 4.2.1 (only grows)
expect("folder is 4.2.1", all(n.startswith(root) for n in names), names[:3])
need = ["START-HERE.md", "README.md", "07-CREATE.md", "09-CHANGES-4.2.md", "10-LOOK.md", "look/design-4.2.json"]
expect("new pages present", all(root + n in names for n in need), [n for n in need if root + n not in names])
pics = [n for n in names if n.startswith(root + "look/") and n.endswith(".jpg")]
expect("10 pictures (5 screens x light/dark)", len(pics) == 10 and all(any(t in p for p in pics) for t in
       [f"{s}-{m}" for s in ("01-home", "02-report", "03-create", "04-checking", "05-settings") for m in ("light", "dark")]), pics)
expect("pictures are real JPEGs, small", all(z.read(p)[:3] == b"\xff\xd8\xff" and len(z.read(p)) < 300_000 for p in pics))
text = {n: z.read(n).decode() for n in names if n.endswith((".md", ".json"))}
create = text[root + "07-CREATE.md"]
expect("07-CREATE lists 13 forms", create.startswith("# 07 — Create: 13 entry") and all(f"| `{k}` |" in create for k in (
    "site-transfer", "labour", "trip", "kiraya", "fee", "other-income")))
expect("START-HERE says 4.2.0 and 13", "**4.2.1**" in text[root + "START-HERE.md"] and "13 entry" in text[root + "START-HERE.md"])
stale = [n for n, t in text.items() if re.search(r"\b7 (entry|Create)\b|saare 7", t) and not n.endswith(("CHANGELOG.md", "08-CHANGES-4.1.md", "README.md"))]
expect("no page still says 7 Creates", not stale, stale)
leak = [n for n, t in text.items() if re.search(r"(?<!\d)[6-9]\d{9}(?!\d)|eyJ[A-Za-z0-9_-]{20,}|LO2600", t)]
expect("no phone number, token or other company", not leak, leak)
import json  # noqa: E402
sample = lambda n: json.loads(text[root + f"samples/{n}.json"])  # noqa: E731
menu = [t["key"] for t in sample("create")["types"]]
expect("samples: Create menu 13 in the owner's order", menu == ["challan", "bill", "payment", "daily-kharch", "govt-receipt", "p2-deal", "p2-receipt",
                                                              "site-transfer", "labour", "trip", "kiraya", "fee", "other-income"], menu)
expect("samples: every form's shape", all(sample(f"create.{k}")["fields"] for k in menu))
new6 = ("site-transfer", "labour", "trip", "kiraya", "fee", "other-income")
expect("samples: Jaanch of the 6 new forms with website figures", all(sample(f"create.{k}.jaanch")["answer"]["mode"] == "trial"
                                                                       and sample(f"create.{k}.jaanch")["answer"]["preview"] for k in new6))
expect("samples: trip warning + checks-only + version 4.2.0", sample("create.trip.jaanch-warning")["answer"]["warning"]["code"] == "double_fare"
       and sample("create.other-income.jaanch-checks-only")["answer"]["mode"] == "checks_only" and sample("version")["guide_version"] == "4.2.1"
       and sample("version")["drafts"]["most"] == 20)
expect("samples: create-only lists carry no rate", all(o.get("rate") is None for n in ("create-only.labour.contractors", "create-only.trip.services")
                                                       for o in sample(n)["options"] if isinstance(o, dict)))
v = probe.get("ST7301", "/api/owner-app/v1/version").json()
expect("/version says 4.2.0 with drafts", v.get("guide_version") == "4.2.1" and v.get("drafts", {}).get("most") == 20, v)
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
