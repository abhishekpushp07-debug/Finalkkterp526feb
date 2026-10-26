"""One-off permission baseline / drift inventory. Never grants any role access.

Run from backend: python tools/snapshot_access_routes.py --output <new-file>
Existing files cannot be overwritten; catalogue changes require code review.
"""
import argparse
import inspect
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    from server import app
    from fastapi.routing import APIRoute
    from access_control.catalog import POLICIES
    rows = {}
    for route in app.routes:
        if not isinstance(route, APIRoute) or not route.path.startswith("/api"):
            continue
        endpoint = inspect.unwrap(route.endpoint)
        for method in sorted(route.methods):
            key = f"{method} {route.path}"
            if key in rows:
                raise RuntimeError(f"Duplicate API route: {key}")
            rows[key] = {**POLICIES[(method, route.path)],
                         "endpoint": f"{endpoint.__module__}.{endpoint.__name__}"}
    with Path(args.output).open("x") as output:
        json.dump(dict(sorted(rows.items())), output, indent=2)
        output.write("\n")
    print(f"Inventoried {len(rows)} method/template pairs; not journey certification")


if __name__ == "__main__":
    main()