"""T1 iter415 (read-only): build the all-entries Excel with the OLD data_workbook (git c3996500) and the NEW one from the same
docs, compare every sheet except History/Read Me cell by cell, and check the new History sheet. Writes nothing to the DB."""
import importlib.util
import io
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
import openpyxl
from pymongo import MongoClient

import data_workbook as new
from backup_format import copied

old_src = subprocess.run(["git", "-C", "/app", "show", "c3996500:backend/data_workbook.py"], capture_output=True, text=True, check=True).stdout
spec = importlib.util.spec_from_loader("old_wb", loader=None)
old = importlib.util.module_from_spec(spec)
exec(old_src, old.__dict__)

db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
SECRET_VAL = re.compile(r"\$2[aby]\$\d\d\$|eyJ[A-Za-z0-9_-]{10,}\.|pbkdf2|argon2")


def docs_of(cid):
    docs = {}
    for name in copied(db.list_collection_names()):
        if name in new.SKIP - {"companies"}:
            continue
        rows = list(db[name].find({"id": cid} if name == "companies" else {"company_id": cid}))
        if rows:
            docs[name] = rows
    return docs


def values(data):
    wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True)
    return wb, wb.sheetnames


for code in sys.argv[1:] or ["FU1750", "ST7301", "JO2026"]:
    comp = db.companies.find_one({"code": code})
    cid = comp["id"]
    docs = docs_of(cid)
    t = time.time(); a = old.build(docs, comp, "x"); ta = time.time() - t
    t = time.time(); b = new.build(docs, comp, "x"); tb = time.time() - t
    wa, na = values(a)
    wb, nb = values(b)
    print(f"== {code}: old {len(a)/1e6:.1f}MB {ta:.1f}s  new {len(b)/1e6:.1f}MB {tb:.1f}s  sheets same list: {na == nb}")
    diffs = 0
    for s in na:
        if s in ("Read Me", "History"):
            continue
        ra = [tuple(c for c in r) for r in wa[s].iter_rows(values_only=True)]
        rb = [tuple(c for c in r) for r in wb[s].iter_rows(values_only=True)]
        if ra != rb:
            diffs += 1
            print("  DIFF in sheet", s)
    print(f"  other sheets compared: {len(na) - 2}, differing: {diffs}")
    # Read Me: only the 'How to read' line may differ
    rma = list(wa["Read Me"].iter_rows(values_only=True))
    rmb = list(wb["Read Me"].iter_rows(values_only=True))
    rd = [i for i, (x, y) in enumerate(zip(rma, rmb)) if x != y]
    print(f"  Read Me differing rows: {rd} (expected [4?,5]) len {len(rma)}/{len(rmb)}; how-to: {rmb[5][1][:200] if len(rmb) > 5 else ''}")
    h = list(wb["History"].iter_rows(values_only=True))
    print(f"  History header ({len(h[0])}): {h[0]}")
    print(f"  History rows {len(h) - 1}, audit_logs in docs {len(docs.get('audit_logs', []))}, old cols {wa['History'].max_column}")
    bad_when = [r for r in h[1:] if r[0] is not None and not hasattr(r[0], 'year')]
    print(f"  non-datetime When: {len(bad_when)}; empty When: {sum(1 for r in h[1:] if r[0] is None)}")
    acts = {}
    mods = {}
    for r in h[1:]:
        acts[r[2]] = acts.get(r[2], 0) + 1
        mods[r[3]] = mods.get(r[3], 0) + 1
    print("  actions:", dict(sorted(acts.items(), key=lambda x: -x[1])[:15]))
    print("  modules:", dict(sorted(mods.items(), key=lambda x: -x[1])[:15]))
    secrets = [r for r in h[1:] if any(isinstance(c, str) and (SECRET_VAL.search(c) or re.search(r"(password|pin hash|pin_hash|token)\s*:", c, re.I)) for c in r)]
    print(f"  rows with secret-looking values: {len(secrets)}", secrets[:2])
    more = [r[6] for r in h[1:] if isinstance(r[6], str) and "more" in r[6] and "… +" in r[6]]
    print(f"  '… +N more' rows: {len(more)}; longest What Changed: {max((len(r[6] or '') for r in h[1:]), default=0)}")
    upd = [r for r in h[1:] if r[2] == "Updated" and r[6]]
    print("  sample Updated:", [(r[3], r[4], r[6][:150]) for r in upd[:3]])
    upd_noarrow = [r for r in upd if "→" not in r[6]]
    print(f"  Updated rows without arrow: {len(upd_noarrow)}", [(r[3], r[6][:120]) for r in upd_noarrow[:3]])
    cr = [r for r in h[1:] if r[2] == "Created" and r[6]]
    print("  sample Created:", [(r[3], r[4], r[6][:150]) for r in cr[:3]])
    print(f"  rows with empty Who: {sum(1 for r in h[1:] if not r[1])}, empty Module: {sum(1 for r in h[1:] if not r[3])}, empty What Changed: {sum(1 for r in h[1:] if not r[6])}")
