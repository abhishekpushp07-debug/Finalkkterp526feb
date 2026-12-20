"""Phase 76 Q-1180…1182 (test-side): judge scan76.mjs results. Hero: on a screen with tiles the largest figure above the fold
is a tile value; raw ISO dates on screen; every tile accent traceable to the website answer (a website green / rose / gold that
breaks its 8-colour rotation, or a negative figure → rose).
usage: python3 scripts/p76/look76.py [dark]  → prints counts + the offenders
"""
import glob
import json
import sys

PAL = ["navy", "teal", "blue", "green", "purple", "rose", "gold", "slate"]
SNAP = "/app/mobile/.snapshot/ST7301/owner/"
MAN = json.load(open(SNAP + "manifest.json"))["answers"]


def answer(asked):
    path = (asked or "").split(" ", 1)[-1]
    return json.load(open(SNAP + MAN[path]["file"]))["body"] if path in MAN else None


def rotation(items):
    """The website's 8-colour rotation: tile i = PAL[start + i] (best start, at least 2 tiles) → a position, not a meaning."""
    fit = lambda k: sum(t.get("tone") == PAL[(k + i) % 8] for i, t in enumerate(items))  # noqa: E731
    best = max(range(8), key=fit)
    return [fit(best) >= 2 and t.get("tone") == PAL[(best + i) % 8] for i, t in enumerate(items)]


def accents(k, v):
    """Every drawn accent traced to the answer; every negative tile figure toned."""
    rid = k.split(":", 1)[1]
    body, bad = answer(v.get("asked")) if f"/reports/{rid}" in (v.get("asked") or "") else None, []
    if not body:
        return [("no answer", v.get("asked"))] if v["accents"] and v.get("tiles") else []
    drawn = {a.rsplit("-accent-", 1)[0]: a.rsplit("-accent-", 1)[1] for a in v["accents"]}
    for i, b in enumerate(body.get("blocks") or []):
        items = b.get("items") or [] if b.get("type") == "tiles" else []
        pos = rotation(items)
        for j, t in enumerate(items):
            tid, neg = f"block-b-{i}-tile-{j}", isinstance(t.get("value"), (int, float)) and t["value"] < 0
            want = t.get("tone") if t.get("tone") in ("green", "rose", "gold") and not pos[j] else "rose" if neg else None
            if tid in v.get("drawn", [tid]) and drawn.get(tid) != want and (tid in drawn or neg):
                bad.append((tid, t.get("label"), t.get("tone"), drawn.get(tid), want))
    return bad


def judge(D):
    hero, iso, deco = [], [], []
    for k, v in D.items():
        if "error" in v:
            hero.append((k, v["error"]))
            continue
        deco += [(k,) + x for x in accents(k, v)]
        big = v["largest"]
        figs = [f for f in v["figs"] if f["top"] < 844]
        if v["tiles"] and big and "-tile-" not in big["id"] and not big["id"].endswith("-value"):  # a website headline is the page's hero
            hero.append((k, big))
        if v["tiles"] and big and any(f["size"] > big["size"] for f in figs):
            hero.append((k, "bigger figure"))
        if v["isoAll"]:
            iso.append((k, v["isoAll"][:3]))
    return hero, iso, deco


def main():
    tag = "-dark" if "dark" in sys.argv else ""
    D = {}
    for f in glob.glob(f"/tmp/p76/scan-[0-9]{tag}.json"):
        D.update(json.load(open(f)))
    hero, iso, deco = judge(D)
    print("screens", len(D), "with tiles", sum(1 for v in D.values() if v.get("tiles")), "hero not largest", len(hero), "raw ISO", len(iso), "accents not traceable / negatives not toned", len(deco))
    for x in hero[:12] + iso[:12] + deco[:12]:
        print("  ", x)


if __name__ == "__main__":
    main()
