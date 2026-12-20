"""Phase 65 (test-side): the audit re-run, same rule as Phase 64 (scripts/p64/audit_md.py `score`), before vs after on the
same recorded answers; before/after pictures of the worst 10 (Phase 64 ranking); the "needs hero hint" section of
WEBSITE-FINAL.md from check65 (every table where the app had to choose the hero itself).
usage: python3 scripts/p65/report65.py <before-tag> <after-tag>   (e.g. p65b p65v2)
"""
import glob
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, "..", "..", "reports-check", "audit65")
AUDIT = os.path.join(HERE, "..", "..", "CARDS-AUDIT.md")
FINAL = "/app/memory/product/WEBSITE-FINAL.md"
exec(open(os.path.join(HERE, "..", "p64", "audit_md.py")).read().split("\ndef main():")[0])  # score(), RULE


def load(tag):
    out = {}
    for f in sorted(glob.glob(f"/tmp/{tag}/audit-*.jsonl")):
        for x in open(f):
            if x.strip():
                r = json.loads(x)
                out[r["key"]] = r
    return {k: r for k, r in out.items() if r["kind"] in ("main", "view") and r.get("status") == 200}


def compose(rid):
    from PIL import Image, ImageDraw, ImageFont
    b, a = (Image.open(f"{SHOTS}/{d}/light/main__{rid}.jpg").convert("RGB") for d in ("before-snap", "after-snap"))
    W = Image.new("RGB", (390 * 2 + 36, 844 + 56), "#EEF4F7")
    d, f = ImageDraw.Draw(W), ImageFont.truetype(os.path.join(HERE, "..", "..", "assets", "fonts", "NotoSans-SemiBold.ttf"), 18)
    d.text((12, 16), "Before (Phase 64)", fill="#0F2733", font=f)
    d.text((390 + 24, 16), "After (Phase 65)", fill="#0F2733", font=f)
    W.paste(b, (12, 48))
    W.paste(a, (390 + 24, 48))
    W.save(f"{SHOTS}/{rid}.before-after.png")


def section(before, after):
    sb = {k: score(r.get("seen")) for k, r in before.items()}
    sa = {k: score(r.get("seen")) for k, r in after.items()}
    both = sorted(set(sb) & set(sa), key=lambda k: -sb[k]["n"])
    mb, ma = statistics.median(sb[k]["n"] for k in both), statistics.median(sa[k]["n"] for k in both)
    out = ["", "## Phase 65 re-run (same rule, same recorded answers)", "",
           f"Screens compared: {len(both)} (main reports + views that answered). Median clutter {mb:.2f} → {ma:.2f} "
           f"({(1 - ma / mb) * 100:.0f} % lower). Worst before {sb[both[0]]['n']:.1f} → worst after {max(sa[k]['n'] for k in both):.1f}.", "",
           "| report | before | after | A | L | F | C | picture |", "|---|---|---|---|---|---|---|---|"]
    for k in both[:10]:
        rid = k.split(":", 1)[1]
        compose(rid)
        x = sa[k]
        out.append(f"| `{rid}` | {sb[k]['score']} | **{x['score']}** | {x['A']} | {x['L']} | {x['F']} | {x['C']} | `reports-check/audit65/{rid}.before-after.png` |")
    worst = sorted(both, key=lambda k: -sa[k]["n"])[:10]
    out += ["", "Worst 10 after: " + ", ".join(f"`{k.split(':', 1)[1]}` {sa[k]['score']}" for k in worst)]
    return out, mb, ma


def hints():
    lines = ["## needs hero hint", "", "Draft, not sent. Tables whose columns carry no hero hint (`role` / `primary`); the app chose the first money column in website order (else the first other figure). One line per report.", ""]
    seen = {}
    for f in sorted(glob.glob("/tmp/p65c/check-*.jsonl")):
        for x in open(f):
            r = json.loads(x)
            for table, col in r.get("guess") or []:
                seen.setdefault(r["key"].split(":", 1)[1], set()).add((table, col))
    for rid, g in sorted(seen.items()):
        lines.append(f"- `{rid}`: " + "; ".join(f'table "{t}" → `{c}`' if c else f'table "{t}" → no figure (title only)' for t, c in sorted(g)))
    return lines


def main():
    os.makedirs(SHOTS, exist_ok=True)
    sec, mb, ma = section(load(sys.argv[1]), load(sys.argv[2]))
    text = open(AUDIT).read().split("\n## Phase 65 re-run")[0].rstrip()
    open(AUDIT, "w").write(text + "\n" + "\n".join(sec) + "\n")
    w = open(FINAL).read()
    head, _, rest = w.partition("\n## needs hero hint")
    tail = rest.split("\n## ", 1)[1] if "\n## " in rest else ""
    open(FINAL, "w").write(head.rstrip() + "\n\n" + "\n".join(hints()) + ("\n\n## " + tail if tail else "\n"))
    print(f"median {mb:.2f} -> {ma:.2f}")


main()
