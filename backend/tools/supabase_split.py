"""Live / Test Supabase split (one-time, preview only): keep this preview's own stored files readable after its keys move to the Test project.
  python tools/supabase_split.py save   -> copies every Supabase file this database points at into a local folder (run BEFORE the keys change)
  python tools/supabase_split.py load   -> puts them into the project the keys point at now (run AFTER), same paths
"""
import asyncio
import hashlib
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from deps import raw_db  # noqa: E402
from documents.drivers import driver, supabase_config  # noqa: E402

BOX = Path("/app/memory/supabase_split")
NAMES = ("supabase", "supabase_drive")


def project():
    return hashlib.sha256(supabase_config()[0].encode()).hexdigest()[:10]


async def objects():
    rows = await raw_db.uploaded_files.find({"driver": {"$in": list(NAMES)}}, {"_id": 0, "driver": 1, "storage_path": 1, "thumb_path": 1, "content_type": 1}).to_list(None)
    return [(r["driver"], path, kind) for r in rows for path, kind in ((r.get("storage_path"), r.get("content_type")), (r.get("thumb_path"), "image/webp")) if path]


async def save():
    BOX.mkdir(parents=True, exist_ok=True)
    kept, missing = [], []
    for name, path, kind in await objects():
        try:
            data = await driver(name).get(path)
        except Exception as error:
            missing.append({"driver": name, "path": path, "error": str(getattr(error, "detail", error))})
            continue
        file = BOX / name / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
        kept.append({"driver": name, "path": path, "content_type": kind, "bytes": len(data)})
    (BOX / "manifest.json").write_text(json.dumps({"from_project": project(), "files": kept, "missing": missing}, indent=1))
    print(f"saved {len(kept)} files ({sum(f['bytes'] for f in kept)} bytes), missing {len(missing)}, project {project()}")


async def load():
    book = json.loads((BOX / "manifest.json").read_text())
    if book["from_project"] == project():
        raise SystemExit("Keys still point at the same Supabase project; nothing to move.")
    done = 0
    for f in book["files"]:
        await driver(f["driver"]).put(f["path"], (BOX / f["driver"] / f["path"]).read_bytes(), f["content_type"])
        done += len(await driver(f["driver"]).get(f["path"])) == f["bytes"]
    print(f"loaded and read back {done} of {len(book['files'])} files into project {project()}")


if __name__ == "__main__":
    asyncio.run({"save": save, "load": load}[sys.argv[1]]())
