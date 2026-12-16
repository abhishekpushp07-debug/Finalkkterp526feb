# Phase 33 (test-side): compare /tmp/lookdiff/a/*.png with /tmp/lookdiff/b/*.png pixel by pixel.
# A pixel "differs" when any channel differs by more than 8 (anti-aliasing noise); prints the share per screen.
# usage: python3 scripts/speed/lookdiff.py [a] [b]
import os
import sys

from PIL import Image, ImageChops

A, B = (sys.argv[1:3] + ["a", "b"])[:2] if len(sys.argv) > 2 else ("a", "b")
root = "/tmp/lookdiff/"
worst = 0.0
for name in sorted(os.listdir(root + A)):
    pa, pb = root + A + "/" + name, root + B + "/" + name
    if not os.path.exists(pb):
        print(f"{name:32} missing in {B}")
        continue
    ia, ib = Image.open(pa).convert("RGB"), Image.open(pb).convert("RGB")
    if ia.size != ib.size:
        print(f"{name:32} size {ia.size} vs {ib.size}")
        continue
    d = ImageChops.difference(ia, ib).convert("L").point(lambda v: 255 if v > 8 else 0)
    n = sum(d.histogram()[255:])
    share = 100 * n / (ia.size[0] * ia.size[1])
    worst = max(worst, share)
    box = d.getbbox()
    print(f"{name:32} {n:7} px differ ({share:.3f} %)" + (f" in {box}" if box else ""))
    if n:
        d.save(root + f"diff-{name}")
print(f"worst {worst:.3f} %")
