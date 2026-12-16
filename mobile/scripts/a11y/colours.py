# usage: python3 scripts/a11y/colours.py  → colour-blind (protan / deutan / tritan) check of the type tones, badge and
# rose/amber/teal inks from src/theme.ts, Light and Dark: contrast on the page surface and how far apart the tones stay
# (CIE76 ΔE in Lab; < 12 = easy to confuse). Machado et al. 2009 matrices, severity 1.0, applied in linear RGB.
import itertools
import re

SRC = open("/app/mobile/src/theme.ts").read()
M = {
    "protan": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    "deutan": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    "tritan": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
}


def block(name):
    a = SRC.index(f"const {name}")
    return SRC[a: SRC.index("\n};", a)]


def hexes(text, keys):
    out = {}
    for k in keys:
        m = re.search(rf"\b{k}: \"(#[0-9A-Fa-f]{{6}})\"", text)
        if m:
            out[k] = m.group(1)
    return out


def tones(scheme):
    m = re.search(rf"{scheme}: \{{ (navy[^}}]*)\}}", SRC)
    return dict(re.findall(r"(\w+): \"(#[0-9A-Fa-f]{6})\"", m.group(1)))


lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
unlin = lambda c: 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
rgb = lambda h: [int(h[i: i + 2], 16) / 255 for i in (1, 3, 5)]


def sim(h, kind):
    if kind == "normal":
        return rgb(h)
    L = [lin(c) for c in rgb(h)]
    return [min(1, max(0, unlin(sum(M[kind][r][i] * L[i] for i in range(3))))) for r in range(3)]


def lum(c):
    r, g, b = [lin(x) for x in c]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def lab(c):
    r, g, b = [lin(x) for x in c]
    x, y, z = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047, 0.2126 * r + 0.7152 * g + 0.0722 * b, (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


de = lambda a, b: sum((p - q) ** 2 for p, q in zip(lab(a), lab(b))) ** 0.5

for scheme in ("light", "dark"):
    t = tones(scheme)
    ink = hexes(block(scheme), ["surface", "roseInk", "amberInk", "teal", "badge", "onBadge"])
    surface = ink.pop("surface")
    every = {**{f"tone.{k}": v for k, v in t.items()}, **ink}
    print(f"\n== {scheme}  (surface {surface})")
    for kind in ("normal", "protan", "deutan", "tritan"):
        worst = min((ratio(sim(v, kind), sim(surface, kind)), k) for k, v in every.items() if k != "onBadge")
        pairs = sorted((de(sim(a, kind), sim(b, kind)), f"{x}~{y}") for (x, a), (y, b) in itertools.combinations(t.items(), 2))
        close = [f"{p} {d:.1f}" for d, p in pairs if d < 12]
        bad = 0
        if "badge" in every and "onBadge" in every:
            bad = ratio(sim(every["badge"], kind), sim(every["onBadge"], kind))
        print(f"{kind:7} lowest contrast {worst[0]:.2f}:1 ({worst[1]})  badge text {bad:.2f}:1  tone pairs ΔE<12: {close or 'none'}")
