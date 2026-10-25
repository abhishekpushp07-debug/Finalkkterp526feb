import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import ART_DIR, CREDS_PATH, MANIFEST_PATH


def ensure_dirs() -> None:
    ART_DIR.mkdir(parents=True, exist_ok=True)


def load_manifest() -> dict[str, Any]:
    ensure_dirs()
    if MANIFEST_PATH.exists():
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {
        "meta": {"story": "clean_story_phase_a", "created_at": datetime.now(timezone.utc).isoformat()},
        "company": {},
        "actors": {},
        "masters": {},
        "events": {},
        "checkpoints": [],
    }


def save_manifest(manifest: dict[str, Any]) -> None:
    ensure_dirs()
    manifest["meta"]["updated_at"] = datetime.now(timezone.utc).isoformat()
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def upsert_manifest_entity(manifest: dict[str, Any], section: str, key: str, value: dict[str, Any]) -> None:
    manifest.setdefault(section, {})
    manifest[section][key] = value
    save_manifest(manifest)


def add_checkpoint(manifest: dict[str, Any], row: dict[str, Any]) -> None:
    manifest.setdefault("checkpoints", []).append(row)
    save_manifest(manifest)


def ensure_credentials_entries(company_code: str, users: list[dict[str, str]]) -> None:
    text = CREDS_PATH.read_text(encoding="utf-8") if CREDS_PATH.exists() else ""
    header = "\n\n## Clean story JC2026 test identities (fictional preview)\n\n"
    if "Clean story JC2026 test identities" not in text:
        text += header + "| Name | Company code | Phone | Role intent | Signup/API status |\n|---|---|---|---|---|\n"
    for u in users:
        marker = f"| {u['name']} | {company_code} | {u['phone']} |"
        if marker in text:
            continue
        text += f"| {u['name']} | {company_code} | {u['phone']} | {u['role']} | created/reused via API |\n"
    Path(CREDS_PATH).write_text(text, encoding="utf-8")
