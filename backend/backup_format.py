"""What a company copy holds and how its file is written: plain functions with no database, so a helper process can use them too."""
import gzip

from bson import json_util

NEVER_COPIED = {"business_locks", "backup_records", "backup_runs", "backup_logs", "company_reset_attempts", "lender_statements",
                "upload_sessions", "upload_chunks", "user_pins",
                # Emergency Lock and linked phones: like PINs, never inside a backup file and never rolled back by a restore
                "company_emergency", "owner_app_links", "security_code_guard"}


def copied(names):
    return [n for n in names if not n.startswith("system.") and n not in NEVER_COPIED]


def pack(manifest, docs):
    lines = [json_util.dumps({"manifest": manifest})]
    for name, rows in docs.items():
        lines.extend(json_util.dumps({"c": name, "d": row}) for row in rows)
    return gzip.compress("\n".join(lines).encode(), compresslevel=6)


def unpack(plain, skip=()):
    """skip: lists not needed by the caller (the Excel); their lines are not even parsed."""
    lines = gzip.decompress(plain).decode().split("\n")
    manifest = json_util.loads(lines[0])["manifest"]
    docs, heads = {}, tuple(json_util.dumps({"c": name})[:-1] + "," for name in skip)
    for line in lines[1:]:
        if heads and line.startswith(heads):
            continue
        row = json_util.loads(line)
        docs.setdefault(row["c"], []).append(row["d"])
    return manifest, docs
