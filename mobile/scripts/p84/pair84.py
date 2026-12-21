"""Phase 84 (test-side): before (row X) over after (row Y) of the same screens, for the paired vision critique.
usage: python3 scripts/p84/pair84.py out.jpg name,name,...   (reads reports-check/light84/{before,after}/<name>.jpg)
"""
import sys

from PIL import Image, ImageDraw, ImageFont

out, names = sys.argv[1], sys.argv[2].split(",")
D, w, h = "/app/mobile/reports-check/light84/", 312, 675
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
W = Image.new("RGB", ((w + 8) * len(names), (h + 36) * 2), "white")
dr = ImageDraw.Draw(W)
for r, s in enumerate("XY"):
    for i, n in enumerate(names):
        x, y = i * (w + 8), r * (h + 36)
        W.paste(Image.open(f"{D}{'before' if s == 'X' else 'after'}/{n}.jpg").resize((w, h)), (x + 4, y + 32))
        dr.text((x + 6, y + 4), f"{s}{i + 1}. {n}", fill="black", font=f)
W.save(out, quality=88)
