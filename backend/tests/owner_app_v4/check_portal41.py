"""Pocket 7-8: the Preview test client end to end (ST7301 owner preview, read only): every ticked report and level with empty filters,
their Excel / PDF, the books list, and an honest Run check (what was really compared)."""
import json
import sys

import httpx

import probe

CP = "/api/client-portal"
bad = []
clients = probe.get("ST7301", f"{CP}/clients").json()
rows = clients.get("clients") or clients.get("items") or clients
pick = [c for c in rows if (c.get("portal") or {}).get("reports")] or rows
client = pick[0]
print("client", client.get("name"), "ticks", (client.get("portal") or {}).get("reports"))
url = probe.post("ST7301", f"{CP}/admin/clients/{client['id']}/preview").json()["url"]
code = url.split("c=")[1]
token = httpx.post(probe.BASE + f"{CP}/v1/session", json={"code": code}, timeout=60).json()["token"]
H = {"Authorization": f"Bearer {token}"}


def get(path):
    return httpx.get(probe.BASE + f"{CP}/v1{path}", headers=H, timeout=240)


me = get("/me").json()
print("groups", [g["name"] for g in me.get("groups") or []], "sites", len(me.get("sites") or []), "downloads", me.get("downloads"))
for g in me.get("groups") or []:
    for r in g["reports"]:
        keys = [f["key"] for f in r.get("filters") or [] if f.get("kind") in ("one", "multi", "text")]
        for q in ("", "?" + "&".join(f"{k}=" for k in keys)) if keys else ("",):
            res = get(f"/reports/{r['id']}{q}")
            if res.status_code != 200:
                bad.append((r["id"], q, res.status_code, res.text[:140]))
        if me.get("downloads") and not r.get("level_of"):
            for fmt in ("xlsx", "pdf"):
                res = get(f"/reports/{r['id']}/download/{fmt}")
                if res.status_code != 200:
                    bad.append((r["id"], fmt, res.status_code, res.text[:140]))
print("books", get("/books").status_code, "packs", get("/packs").status_code)
check = probe.post("ST7301", f"{CP}/admin/clients/{client['id']}/check").json()
print("check:", check["message"])
for r in check["check"].get("reports") or []:
    n = r.get("numbers") or {}
    print("  ", r["id"], "ok", r["ok"], "tested", n.get("tested"), "lines", len(n.get("lines") or []), "bad", [x["name"][:50] for x in n.get("lines") or [] if not x["ok"]][:3], r.get("error"))
print("BAD", len(bad), json.dumps(bad, indent=0)[:3000])
sys.exit(1 if bad else 0)
