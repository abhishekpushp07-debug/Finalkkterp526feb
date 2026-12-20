"""Phase 79 (test-side): each critique shot beside its owner reference → reports-check/audit79/pairs/<theme>-<ref>.jpg
(the references are only read here, never copied into the app). usage: python3 scripts/p79/pair79.py"""
from PIL import Image

REF = "/app/memory/product/look-ref/inspo3/inspo_{}.jpg"
SHOTS = {1: "ref1-segments", 2: "ref2-orb", 3: "important", 4: "ref4-home"}
BASE = "/app/mobile/reports-check/audit79"
for theme in ("light", "dark"):
    for n, name in SHOTS.items():
        ref = Image.open(REF.format(n)).convert("RGB")
        shot = Image.open(f"{BASE}/after/{theme}/{name}.jpg").convert("RGB")
        h = shot.height
        ref = ref.resize((round(ref.width * h / ref.height), h))
        out = Image.new("RGB", (ref.width + shot.width + 16, h), (255, 255, 255))
        out.paste(ref, (0, 0))
        out.paste(shot, (ref.width + 16, 0))
        import os
        os.makedirs(f"{BASE}/pairs", exist_ok=True)
        out.save(f"{BASE}/pairs/{theme}-ref{n}.jpg", quality=80)
        print("pair", theme, n)
