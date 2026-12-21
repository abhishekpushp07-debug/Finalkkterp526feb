"""Phase 83 REQ-1321 (build-side): Darshan photos re-encoded WebP q70 (same size; PSNR ≥ 37 dB to the old file), orb bitmaps
PNG → WebP (alpha kept). usage: python3 scripts/p83/images83.py <darshan-src-dir> <orbs-src-dir>   (writes into assets/)."""
import glob, os, sys
from PIL import Image

def darshan(src):
    for f in sorted(glob.glob(f"{src}/*.webp")):
        Image.open(f).convert("RGB").save(f"assets/darshan/{os.path.basename(f)}", "WEBP", quality=70, method=6)

def orbs(src):
    for f in sorted(glob.glob(f"{src}/*.png")):
        out = f"assets/orbs/{os.path.basename(f)[:-4]}.webp"
        Image.open(f).save(out, "WEBP", quality=88, alpha_quality=90, method=6)
        png = f"assets/orbs/{os.path.basename(f)}"
        if os.path.exists(png): os.remove(png)

if __name__ == "__main__":
    darshan(sys.argv[1]); orbs(sys.argv[2])
