"""Phase 75 REQ-1165 (test-side only): writes /app/mobile/SIGN-OFF-REPORTS.md for the owner, in plain Hindi-English.
Before = the Phase 64 audit (CARDS-AUDIT.md scores, reports-check/audit64 pictures); now = `TAG=p75 DIR=signoff75 FILL=…` audit64 run.
usage: python3 scripts/p75/signoff75.py"""
import glob
import json
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(HERE, "..", "..")
exec(open(os.path.join(HERE, "..", "p64", "audit_md.py")).read().split("\ndef main():")[0])  # score()
SHOTS = os.path.join(APP, "reports-check", "signoff75")


def before():
    rows = re.findall(r"^\| \d+ \| `([^`]+)` ([^|]+) \| \*\*([\d.]+)\*\*", open(os.path.join(APP, "CARDS-AUDIT.md")).read(), re.M)
    return [(rid, name.strip(), float(sc)) for rid, name, sc in rows[:10]]


def now():
    return {r["report"]: r for f in glob.glob("/tmp/p75/audit-*.jsonl") for r in map(json.loads, open(f)) if r.get("kind") == "main"}


def counts():
    text = open("/app/memory/product/WEBSITE-FINAL.md").read()
    get = lambda pat: int(re.search(pat, text).group(1))  # noqa: E731
    return {"nc": get(r"## 1\. Numbers that disagree — (\d+)"), "h": get(r"## 2\. Hero hints needed — (\d+)"), "t": get(r"## 3\. Open targets needed — (\d+)"),
            "p": get(r"## 4\. Other asks — (\d+)"), "ex": get(r"## Explained[^—]*— (\d+)"), "done": get(r"## Done[^\n]*— (\d+)")}


def pairs(b, n):
    out = []
    for i, (rid, name, old) in enumerate(b, 1):
        r = n.get(rid)
        new = score(r.get("seen")) if r else None
        for t in ("light", "dark"):
            os.makedirs(f"{SHOTS}/before/{t}", exist_ok=True)
            src = os.path.join(APP, "reports-check", "audit64", t, f"main__{rid}.jpg")
            if os.path.exists(src):
                shutil.copy(src, f"{SHOTS}/before/{t}/main__{rid}.jpg")
        out += [f"### {i}. {name} (`{rid}`) — clutter {old:.1f} → {new['score'] if new else '—'}", "",
                "| | Pehle (Phase 64) | Ab |", "|---|---|---|",
                f"| Light | ![](reports-check/signoff75/before/light/main__{rid}.jpg) | ![](reports-check/signoff75/light/main__{rid}.jpg) |",
                f"| Dark | ![](reports-check/signoff75/before/dark/main__{rid}.jpg) | ![](reports-check/signoff75/dark/main__{rid}.jpg) |", ""]
    return out


def write(facts):
    b, n, c = before(), now(), counts()
    new = [float(score(n[r]["seen"])["score"]) for r, _, _ in b if r in n]
    head = ["# SIGN-OFF-REPORTS — reports ka kaam poora (Phase 64 → 75)", "",
            "Yeh page owner ke liye hai: pehle aur ab ki tasveerein, kitna saaf hua, kya tap hota hai, aur website se kya baaki hai.",
            "Sab tasveerein snapshot (19 Dec 2026 ki live recording) se, 390 × 844 phone size, light + dark.", "",
            "## Kitna saaf hua (clutter score: kam = saaf)", "",
            f"- Sabse bhare 10 reports: pehle median **{sorted(x[2] for x in b)[4]:.1f}**, ab median **{sorted(new)[len(new) // 2] if new else '—'}** (score = cards + lambi lines + ek card me kai figures + bahut rang).",
            "- Sab 139 screens (Phase 68 naap): median 14.22 → 8.00.", ""]
    tap = ["## Kya tap hota hai", "", *facts, "",
           "## Website se kya baaki hai (WEBSITE-FINAL.md, ek baar bhejna hai)", "",
           f"- {c['nc']} jagah do reports ka figure alag (NC) · {c['h']} hero hints · {c['t']} card ke tap ka rasta · {c['p']} chhote asks.",
           f"- {c['ex']} cheezein website ki apni line se sahi saabit (koi kaam nahi) · {c['done']} pehle hi ho chuki.", "",
           "## 10 pehle / ab", ""]
    open(os.path.join(APP, "SIGN-OFF-REPORTS.md"), "w").write("\n".join(head + tap + pairs(b, n)))
    print("pairs", len(b), "now scores", new, c)


if __name__ == "__main__":
    write(json.load(open("/tmp/p75/facts.json")))
