"""Lean kit: reading ledger. Which file was read (and which lines), only scanned, or still waiting. A file that changed
since it was read goes back to "reread". Ledger: /app/memory/lean/ledger.json (built from census.json).
python3 ledger.py init                       # add every census file (new ones as "pending"); marks changed files "reread"
python3 ledger.py mark PATH read 1-80 200-260 [--note TEXT]   # or: scanned / read (whole file)
python3 ledger.py status [MODULE]            # counts by state (+ up to 10 waiting files of MODULE)"""
import json
import pathlib
import sys

CENSUS = pathlib.Path("/app/memory/lean/census.json")
LEDGER = pathlib.Path("/app/memory/lean/ledger.json")


def load():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else {}


def save(ledger):
    LEDGER.write_text(json.dumps(ledger, indent=0, sort_keys=True))


def merge(ranges):
    out = []
    for a, b in sorted(ranges):
        if out and a <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def init():
    census, ledger = json.loads(CENSUS.read_text()), load()
    added = changed = 0
    for path, f in census.items():
        row = ledger.get(path)
        if row is None:
            ledger[path] = {"state": "pending", "sha": f["sha"], "lines": f["lines"], "module": f["module"], "read": [], "note": ""}
            added += 1
        elif row["sha"] != f["sha"]:
            row.update(sha=f["sha"], lines=f["lines"], read=[], state="reread" if row["state"] != "pending" else "pending")
            changed += 1
    gone = [p for p in ledger if p not in census]
    for p in gone:
        del ledger[p]
    save(ledger)
    print(f"ledger: {len(ledger)} files, added {added}, changed {changed}, removed {len(gone)}")


def mark(path, state, *args):
    ledger = load()
    row = ledger[path]
    note = args[args.index("--note") + 1] if "--note" in args else None
    spans = [a for a in args if "-" in a and a.replace("-", "").isdigit()]
    if spans:
        row["read"] = merge(row["read"] + [list(map(int, s.split("-"))) for s in spans])
        covered = sum(b - a + 1 for a, b in row["read"])
        row["state"] = "read" if covered >= row["lines"] else "partly"
    else:
        row["state"] = state
        if state == "read":
            row["read"] = [[1, row["lines"]]]
    if note:
        row["note"] = note
    save(ledger)
    print(path, row["state"], row["read"][:6])


def status(module=None):
    ledger = load()
    counts = {}
    for row in ledger.values():
        counts[row["state"]] = counts.get(row["state"], 0) + 1
    print("ledger states:", counts)
    if module:
        waiting = [p for p, r in ledger.items() if r["module"] == module and r["state"] in ("pending", "reread", "partly")]
        print(f"{module}: {len(waiting)} waiting", waiting[:10])


if __name__ == "__main__":
    command, *rest = sys.argv[1:] or ["status"]
    {"init": init, "mark": mark, "status": status}[command](*rest)
