"""Compare two b_dues_probe snapshots: every answer must be identical (notes compared as a set: their order already follows
which party's ledger finished first). Usage: python tests/tools/b_dues_compare.py before after"""
import json
import sys

PATH = "/app/test_reports/phase3_snaps/{}.json"


def steady(value):
    if isinstance(value, dict):
        return {k: (sorted(json.dumps(x, sort_keys=True) for x in v) if k in ("notes", "unread") else steady(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [steady(x) for x in value]
    return value


def main(a, b):
    old, new = (json.load(open(PATH.format(x)))["answers"] for x in (a, b))
    same = diff = 0
    for key in sorted(set(old) | set(new)):
        if steady(old.get(key)) == steady(new.get(key)):
            same += 1
        else:
            diff += 1
            print("DIFFERENT:", key)
    costs = [json.load(open(PATH.format(x)))["cost"] for x in (a, b)]
    for key in sorted(costs[0]):
        if key.endswith("dues {}") or key.endswith("showcase"):
            print(f"{key:55s} {costs[0][key]['commands']:>5} -> {costs[1][key]['commands']:>5} cmds   {costs[0][key]['ms']:>5} -> {costs[1][key]['ms']:>5} ms")
    print("same", same, "different", diff)
    return diff


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1], sys.argv[2]) else 0)
