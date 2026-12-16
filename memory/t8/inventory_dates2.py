"""Read-only: every business write route (POST/PUT/PATCH) and the date fields its body takes."""
import os, sys
sys.path.insert(0, "/app/backend"); os.chdir("/app/backend")
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
import server  # noqa
from fastapi.routing import APIRoute
from pydantic import BaseModel
from access_control.catalog import POLICIES

def dates(model, prefix=""):
    out = []
    for name, f in model.model_fields.items():
        ann = f.annotation
        sub = [a for a in getattr(ann, "__args__", ()) if isinstance(a, type) and issubclass(a, BaseModel)]
        if isinstance(ann, type) and issubclass(ann, BaseModel):
            sub.append(ann)
        for s in sub:
            for a in getattr(s, "__args__", ()) or []:
                pass
            out += dates(s, f"{prefix}{name}.")
        if "date" in name.lower() or name.lower() in ("day", "on", "when", "month"):
            out.append(prefix + name)
    return out

rows = []
for r in server.app.routes:
    if not isinstance(r, APIRoute) or not set(r.methods) & {"POST", "PUT", "PATCH"}:
        continue
    for m in set(r.methods) & {"POST", "PUT", "PATCH"}:
        pol = POLICIES.get((m, r.path), {})
        if pol.get("kind") != "business" or pol.get("action") in ("view", "export"):
            continue
        body = [p for p in r.dependant.body_params]
        fields = []
        for p in body:
            t = p.type_ if hasattr(p, "type_") else getattr(p.field_info, "annotation", None)
            t = getattr(p, "type_", None) or getattr(p, "annotation", None)
            try:
                if isinstance(t, type) and issubclass(t, BaseModel):
                    fields += dates(t)
                elif "date" in p.name:
                    fields.append(p.name)
            except Exception:
                pass
        qd = [q.name for q in r.dependant.query_params if "date" in q.name]
        rows.append((m, r.path, pol.get("action"), fields, qd, [p.name for p in body]))
for row in sorted(rows, key=lambda x: x[1]):
    if row[3] or row[4]:
        print(row[0], row[1], row[2], "|", ", ".join(row[3]), "| q:", ",".join(row[4]))
print("total business write routes", len(rows), "with dates", sum(1 for r in rows if r[3] or r[4]))
print("no-body-model routes", sum(1 for r in rows if not r[5]))
for r in rows:
    if not r[5] or (not r[3] and r[2] == "create"):
        print("NB", r[0], r[1], r[2], r[5])
