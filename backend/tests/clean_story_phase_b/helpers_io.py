import json
from datetime import datetime, timezone
from typing import Any

from .config import MANIFEST_PATH, PHASE_B_DIR


def ensure_dirs() -> None:
    PHASE_B_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)


def load_manifest() -> dict[str, Any]:
    ensure_dirs()
    if not MANIFEST_PATH.exists():
        raise AssertionError(f"Missing root manifest: {MANIFEST_PATH}")
    return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))


def save_manifest(manifest: dict[str, Any]) -> None:
    ensure_dirs()
    manifest.setdefault("meta", {})["updated_at"] = datetime.now(timezone.utc).isoformat()
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def upsert_event(manifest: dict[str, Any], key: str, value: dict[str, Any]) -> None:
    manifest.setdefault("events", {})[key] = value
    save_manifest(manifest)


def add_checkpoint(manifest: dict[str, Any], row: dict[str, Any]) -> None:
    manifest.setdefault("checkpoints", []).append(row)
    save_manifest(manifest)


def write_json(path, payload: dict[str, Any]) -> None:
    ensure_dirs()
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
