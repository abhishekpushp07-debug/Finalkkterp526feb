"""Lean files audit (read-only, GET only): entry photos + Company Drive.
1. Owner: every live file opens, and its bytes are exactly the stored ones (size + sha256); thumbnails open as images.
2. Every non-owner who can sign in: a file opens only when the rule says so (module right + own site; Drive: the folders his Drive
   home shows). A 200 outside = leak; a refusal inside = too strict (both listed). Other company: 404. No sign-in: 401.
usage: python3 files_audit.py [CODE ...]"""
import hashlib
import json
import sys
from collections import Counter

import requests

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import API, database, people, session, tag  # noqa: E402

sys.path.insert(0, "/app/backend")
from documents.service import MODULES  # noqa: E402

GONE = 410


def url_of(f, variant):
    if f["module"] == "drive":
        return f"{API}/drive/files/{f['id']}/{variant}", {}
    return f"{API}/documents/files/{f['id']}/{variant}", {"module": f["module"], "entity_id": f["entity_id"]}


def entity_site(db, f):
    if f["module"] == "drive":
        return None, True
    cfg = MODULES.get(f["module"])
    if not cfg:
        return None, False
    e = db[cfg["collection"]].find_one({"id": f["entity_id"], "company_id": f["company_id"]}, {"_id": 0}) or {}
    if not e:
        return None, False
    if cfg["parent"]:
        up = db[cfg["parent"][0]].find_one({"id": e.get(cfg["parent"][1]), "company_id": f["company_id"]}, {"_id": 0, "site_id": 1, "office_site_id": 1}) or {}
        return e.get("site_id") or up.get("site_id") or up.get("office_site_id"), True
    return (e.get(cfg["site"]) if cfg["site"] else None), True


def may(me, f, site, roots):
    if f["module"] == "drive":
        return f["entity_id"] in roots
    cfg, keys = MODULES[f["module"]], set(me.get("permission_keys") or [])
    view = me.get("is_super_admin") or f"{cfg['perm']}.view" in keys or \
        (f"{cfg['perm']}.approve" if cfg["private"] else "workflow.checking.view") in keys
    mine = not me.get("assigned_site_ids") or site in me["assigned_site_ids"]
    return bool(view and (not site or mine))


def main(codes):
    db, counts, problems, notes = database(), Counter(), [], []
    files = list(db.uploaded_files.find({"is_deleted": {"$ne": True}, **({"company_id": {"$in": [c["id"] for c in db.companies.find(
        {"code": {"$in": codes}}, {"_id": 0, "id": 1})]}} if codes else {})}, {"_id": 0}))
    by_company = {}
    for f in files:
        by_company.setdefault(f["company_id"], []).append(f)
    owners = {c["id"]: (c, u) for c, u in people(db, codes or None, owners=True)}
    for cid, rows in by_company.items():
        if cid not in owners:
            notes.append(f"no owner session for a company with {len(rows)} files")
            continue
        s = session(*owners[cid])
        for f in rows:
            url, params = url_of(f, "original")
            r = s.get(url, params=params, timeout=120)
            counts[f"owner_original_{r.status_code}"] += 1
            if r.status_code == GONE:
                continue
            if r.status_code == 404 and f["module"] != "drive" and not entity_site(db, f)[1]:
                counts["orphan_register_no_entry"] += 1   # register row of an entry that never existed (old test fixture)
                continue
            if r.status_code != 200:
                problems.append(f"owner {f['module']} file {f['id'][:8]} ({f.get('driver')}): HTTP {r.status_code}")
                continue
            if len(r.content) != f.get("size") or hashlib.sha256(r.content).hexdigest() != f.get("sha256"):
                problems.append(f"owner {f['module']} file {f['id'][:8]} ({f.get('driver')}): bytes differ from the stored size/sha256")
            counts[f"bytes_ok_{f.get('driver')}"] += 1
            if f.get("thumb_path"):
                url, params = url_of(f, "thumb")
                t = s.get(url, params=params, timeout=60)
                counts[f"thumb_{t.status_code}"] += 1
                if t.status_code != 200 or not t.headers.get("content-type", "").startswith("image/"):
                    problems.append(f"owner thumb {f['id'][:8]}: HTTP {t.status_code}")
        other = next((o for o in owners if o != cid), None)
        if other:
            t = session(*owners[other])
            for f in rows[:20]:
                url, params = url_of(f, "thumb")
                st = t.get(url, params=params, timeout=60).status_code
                counts[f"other_company_{st}"] += 1
                if st < 300:
                    problems.append(f"another company's owner opened file {f['id'][:8]}")
        for f in rows[:5]:
            url, params = url_of(f, "thumb")
            st = requests.get(url, params=params, timeout=30).status_code
            counts[f"no_sign_in_{st}"] += 1
            if st != 401:
                problems.append(f"no sign-in file {f['id'][:8]}: HTTP {st}")
        sites = {f["id"]: entity_site(db, f) for f in rows}
        for company, user in people(db, [owners[cid][0]["code"]]):
            p = session(company, user)
            me = p.get(f"{API}/auth/me", timeout=60).json()["user"]
            home = p.get(f"{API}/drive/home", timeout=60)
            roots = {x["key"] for x in (home.json().get("sections", []) + home.json().get("sites", []))} if home.status_code == 200 else set()
            counts["people"] += 1
            for f in rows:
                url, params = url_of(f, "thumb")
                st = p.get(url, params=params, timeout=60).status_code
                allowed = may(me, f, sites[f["id"]][0], roots)
                counts[f"person_{'allowed' if allowed else 'refused'}_{st}"] += 1
                if st == 200 and not allowed:
                    problems.append(f"{tag(company, user)} opened {f['module']} file {f['id'][:8]} outside his rule")
                elif st in (401, 403, 404) and allowed and sites[f["id"]][1]:
                    notes.append(f"{tag(company, user)} refused {f['module']} file {f['id'][:8]} the rule allows ({st})")
    print(json.dumps(dict(sorted(counts.items()))))
    print(f"files {len(files)} problems {len(problems)} notes {len(notes)}")
    for line in problems[:20] + notes[:10]:
        print(" ", line[:200])
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
