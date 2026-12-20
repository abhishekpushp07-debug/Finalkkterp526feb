"""Phase 74 Q-1140 (test-side only): every item in WEBSITE-FINAL.md has a report id, figures (or a target) and a priority.
Items: NC blocks (section 1), H-n, T-n, P-n lines, and the explained items. Prints each item that misses a field; exit 1 if any.
usage: python3 scripts/p74/lint74.py [path]
"""
import re
import sys

PATH = sys.argv[1] if len(sys.argv) > 1 else "/app/memory/product/WEBSITE-FINAL.md"
RID = re.compile(r"`[a-z0-9/{}][a-z0-9._/{}*-]*")
FIG = re.compile(r"\d[\d,]*(\.\d+)?")
PRIO = re.compile(r"priority: (high|medium|low|none \(explained\))")
START = re.compile(r"^- (\*\*NC-\d+|H-\d+ ·|T-\d+ ·|P-\d+ |\*\*(NC|E)-\d+\*\* ·)")


def items(lines):
    out, cur = [], None
    for l in lines:
        if START.match(l):
            cur = [l]
            out.append(cur)
        elif cur is not None and l.startswith("  - "):
            cur.append(l)
        else:
            cur = None
    return ["\n".join(x) for x in out]


def missing(item):
    gaps = []
    if not RID.search(item):
        gaps.append("report id")
    kind = re.match(r"^- \**(NC|H|T|P|E)", item).group(1)
    if kind == "NC" and item.startswith("- **NC") and "report A:" in item:
        for f in ("report A:", "report B:", "difference:", "dates:", "live-confirmed:", "website words"):
            if f not in item:
                gaps.append(f)
        if not FIG.search(item.split("report A:")[1]):
            gaps.append("figures")
    elif kind == "H" and "lead with" not in item:
        gaps.append("column / tile to lead with")
    elif kind == "T" and not re.search(r"target: `[^`]+`", item):
        gaps.append("target")
    elif kind == "P" and not re.search(r"· (figures|target): \S", item):
        gaps.append("figures / target")
    elif kind in ("NC", "E") and "report A:" not in item and not FIG.search(item):
        gaps.append("figures")
    if not PRIO.search(item):
        gaps.append("priority")
    return gaps


def main():
    found = items(open(PATH).read().split("\n"))
    bad = [(i.split("\n")[0][:90], g) for i in found if (g := missing(i))]
    kinds = {}
    for i in found:
        k = re.match(r"^- \**(NC|H|T|P|E)", i).group(1)
        kinds[k] = kinds.get(k, 0) + 1
    for head, g in bad:
        print("MISSING", g, "—", head)
    print(f"items {len(found)} {kinds} · missing fields: {len(bad)}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
