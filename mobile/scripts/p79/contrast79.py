"""Phase 79 Q-1243 (test-side): WCAG contrast of the words under the lens / on the new glass, from the crops measure79.mjs saved.
Each crop is the word's own box: pixels near the computed text colour are the glyphs, the rest is what sits behind them.
Ratio = text colour vs the median of the behind pixels (also vs their 10 % worst end, reported). AA = 4.5 (3.0 for ≥ 18.66 px bold).
usage: python3 scripts/p79/contrast79.py → prints one line per crop + the count below AA
"""
import json
import re
import sys

from PIL import Image


def lum(c):
    def ch(v):
        v = v / 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def ratio(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def one(item):
    text = tuple(int(x) for x in re.findall(r"\d+", item["color"])[:3])
    px = list(Image.open(item["file"]).convert("RGB").getdata())
    far = [p for p in px if sum(abs(p[i] - text[i]) for i in range(3)) > 120]
    if not far:
        return None
    far.sort(key=lum)
    mid = far[len(far) // 2]
    worst = far[int(len(far) * 0.1)] if lum(text) < 0.5 else far[int(len(far) * 0.9)]
    return round(ratio(text, mid), 2), round(ratio(text, worst), 2)


def main():
    below = 0
    for theme in ("light", "dark"):
        try:
            crops = json.load(open(f"/tmp/m79-{theme}.json")).get("crops", [])
        except FileNotFoundError:
            continue
        for c in crops:
            r = one(c)
            if r is None:
                continue
            bad = r[0] < 4.5
            below += bad
            print(theme, c["name"], "median", r[0], "worst10", r[1], "BELOW AA" if bad else "ok")
    print("below AA", below)
    sys.exit(0)


if __name__ == "__main__":
    main()
