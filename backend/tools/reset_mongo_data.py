# INTENTION: Delete ONLY DATA (documents) from MongoDB collections while preserving
# indexes/collections/schema. This is for preview/staging/testing ONLY.
# It must NEVER run on production.
#
# Default = DRY RUN (kuch delete nahi karega)
# Delete tabhi karega jab 3 guards pass hon:
#   1. ENV_NAME prod nahi
#   2. ALLOW_DATA_RESET=YES set
#   3. --apply + --confirm "DELETE_DATA_ONLY" provided
#
# Usage:
#   DRY RUN:  python tools/reset_mongo_data.py
#   APPLY:    ALLOW_DATA_RESET=YES python tools/reset_mongo_data.py --apply --confirm "DELETE_DATA_ONLY"
#   PARTIAL:  ALLOW_DATA_RESET=YES python tools/reset_mongo_data.py --include bills payments --apply --confirm "DELETE_DATA_ONLY"

import os
import sys
import argparse
import asyncio
from datetime import datetime, timezone

from motor.motor_asyncio import AsyncIOMotorClient


SAFE_ENVS = {"dev", "test", "testing", "staging", "preview", "local", "unknown"}
SYSTEM_PREFIXES = ("system.",)
DEFAULT_EXCLUDE = set()


def require(condition, msg):
    if not condition:
        print(f"\n  SAFETY BLOCK: {msg}\n", file=sys.stderr)
        sys.exit(2)


async def main():
    p = argparse.ArgumentParser(description="MongoDB DATA ONLY reset (preserves indexes).")
    p.add_argument("--mongo-uri", default=os.getenv("MONGO_URL"),
                   help="Mongo connection string (or set MONGO_URL).")
    p.add_argument("--db", default=os.getenv("DB_NAME"),
                   help="Database name (or set DB_NAME).")
    p.add_argument("--apply", action="store_true", help="Actually delete data (default is dry-run).")
    p.add_argument("--confirm", default="", help='Must be exactly: "DELETE_DATA_ONLY"')
    p.add_argument("--exclude", nargs="*", default=[],
                   help="Collection names to exclude from wiping.")
    p.add_argument("--include", nargs="*", default=[],
                   help="If provided, ONLY these collections will be wiped.")
    args = p.parse_args()

    env_name = (os.getenv("ENV_NAME") or os.getenv("APP_ENV") or "unknown").lower()
    allow_reset = (os.getenv("ALLOW_DATA_RESET") or "").strip().upper()

    # ── SAFETY GUARDS ──
    require(args.mongo_uri, "Missing Mongo URI. Provide --mongo-uri or set MONGO_URL.")
    require(args.db, "Missing DB name. Provide --db or set DB_NAME.")
    require(env_name in SAFE_ENVS, f"ENV_NAME='{env_name}' not in safe list {sorted(SAFE_ENVS)}.")
    require(allow_reset == "YES", "Set env ALLOW_DATA_RESET=YES to allow reset.")
    if args.apply:
        require(args.confirm == "DELETE_DATA_ONLY",
                'For APPLY mode, pass: --confirm "DELETE_DATA_ONLY"')

    # ── CONNECT ──
    client = AsyncIOMotorClient(args.mongo_uri)
    db = client[args.db]

    all_cols = await db.list_collection_names()
    user_cols = [c for c in sorted(all_cols) if not c.startswith(SYSTEM_PREFIXES)]

    exclude = DEFAULT_EXCLUDE | set(args.exclude)
    if args.include:
        targets = [c for c in user_cols if c in set(args.include)]
    else:
        targets = [c for c in user_cols if c not in exclude]

    # ── REPORT ──
    before = []
    for name in targets:
        cnt = await db[name].estimated_document_count()
        before.append((name, int(cnt)))
    total_before = sum(c for _, c in before)

    print()
    print("=" * 64)
    print("  MongoDB DATA RESET (DATA ONLY) — WORLD-BEST SAFE MODE")
    print("-" * 64)
    print(f"  Time:        {datetime.now(timezone.utc).isoformat()}")
    print(f"  ENV_NAME:    {env_name}")
    print(f"  DB:          {args.db}")
    print(f"  Mode:        {'APPLY (DELETE)' if args.apply else 'DRY-RUN (NO DELETE)'}")
    print(f"  Targets:     {len(targets)} collections")
    print("-" * 64)
    for name, cnt in before:
        marker = " *" if cnt > 0 else ""
        print(f"  {name:40s} {cnt:>8,d}{marker}")
    print("-" * 64)
    print(f"  TOTAL DOCS (targets): {total_before:,d}")
    print("=" * 64)

    if not args.apply:
        print("\n  DRY-RUN complete. Nothing deleted.\n")
        client.close()
        return

    # ── WIPE ──
    wiped_cols = 0
    deleted_docs = 0
    for name in targets:
        res = await db[name].delete_many({})
        wiped_cols += 1
        deleted_docs += int(res.deleted_count)

    # ── VERIFY ──
    total_after = 0
    for name in targets:
        total_after += await db[name].estimated_document_count()

    print()
    print("=" * 64)
    print("  DELETE COMPLETE (DATA ONLY)")
    print("-" * 64)
    print(f"  Collections wiped: {wiped_cols}")
    print(f"  Docs deleted:      {deleted_docs:,d}")
    print(f"  Docs remaining:    {total_after:,d}")
    if total_after != 0:
        print("  WARNING: Some docs remain. Check capped collections or permissions.")
    else:
        print("  All target collections are empty. Indexes preserved.")
    print("=" * 64)
    print()

    client.close()


if __name__ == "__main__":
    asyncio.run(main())
