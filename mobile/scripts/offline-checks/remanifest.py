"""Phase 73 (test-side): rebuild .snapshot/<co>/<role>/manifest.json from the answer files themselves (each file keeps its
path / status / at), e.g. after a recorder crash cut the manifest short. Read-only toward the website (no calls).
usage: python3 scripts/offline-checks/remanifest.py ST7301 owner [/path/old-manifest.json]"""
import glob
import json
import os
import sys

co, role = sys.argv[1], sys.argv[2]
d = os.path.join(os.path.dirname(__file__), "..", "..", ".snapshot", co, role)
old = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {"answers": {}}
answers = {}
for f in glob.glob(f"{d}/*.json"):
    if f.endswith("manifest.json"):
        continue
    try:
        r = json.load(open(f))
    except ValueError:
        print("unreadable", f)
        continue
    if not isinstance(r, dict) or "path" not in r:
        continue
    gv = r["body"].get("guide_version") if isinstance(r.get("body"), dict) else None
    was = answers.get(r["path"])
    # archived copies (e.g. catalog-5.5.0.json) share a path: the newest answer wins, a tie goes to the file the old manifest named
    if was and (was["at"], was["file"] == old["answers"].get(r["path"], {}).get("file")) >= (r["at"], os.path.basename(f) == old["answers"].get(r["path"], {}).get("file")):
        continue
    answers[r["path"]] = {"file": os.path.basename(f), "status": r["status"], "at": r["at"], "guide_version": gv}
out = dict(old, answers=answers)
json.dump(out, open(f"{d}/manifest.json", "w"), ensure_ascii=False, indent=0)
print(len(answers), "answers;", len(set(answers) - set(old["answers"])), "new;", len(set(old["answers"]) - set(answers)), "missing vs old")
