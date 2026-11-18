"""Where backup files live: an encrypted copy on this server's disk AND an encrypted off-server copy (Emergent object storage).

File format: first line `SITEPE-BACKUP-V1`, then one Fernet token per line; each token is a 4 MB slice of a gzip'd JSON-lines body.
Off-server objects are written in 8 MB parts so large companies never need one huge request."""
import asyncio
import base64
import hashlib
import os
from pathlib import Path

import requests
from cryptography.fernet import Fernet, InvalidToken

APP_PREFIX = "sitepe"
LOCAL_ROOT = Path("/app/backups/companies")
MAGIC = b"SITEPE-BACKUP-V1\n"
SLICE, PART = 4 * 1024 * 1024, 8 * 1024 * 1024
_storage_key = None


class BackupStoreError(Exception):
    pass


def _fernet():
    key = os.environ.get("BACKUP_ENCRYPTION_KEY")
    if not key:
        raise BackupStoreError("Backup encryption key is not set up")
    return Fernet(key.encode())


def key_fingerprint():
    key = os.environ.get("BACKUP_ENCRYPTION_KEY")
    return hashlib.sha256(key.encode()).hexdigest()[:12] if key else None


def encrypt(plain: bytes) -> bytes:
    f = _fernet()
    return MAGIC + b"\n".join(f.encrypt(plain[i:i + SLICE]) for i in range(0, max(len(plain), 1), SLICE))


def decrypt(blob: bytes) -> bytes:
    if not blob.startswith(MAGIC):
        raise BackupStoreError("Not a SitePe backup file")
    f = _fernet()
    try:
        return b"".join(f.decrypt(token) for token in blob[len(MAGIC):].split(b"\n") if token)
    except InvalidToken:
        raise BackupStoreError("This backup was locked with a different key and cannot be opened") from None


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ── Local disk copy ──────────────────────────────────────────────────────────
def local_path(company_id, day, backup_id) -> Path:
    return LOCAL_ROOT / company_id / day / f"{backup_id}.sitepe"


def write_local(path: Path, blob: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part")
    tmp.write_bytes(blob)
    os.replace(tmp, path)


def read_local(path: str):
    p = Path(path)
    return p.read_bytes() if p.is_file() else None


def delete_local(path: str):
    p = Path(path or "")
    if p.is_file():
        p.unlink()


# ── Off-server copy (Emergent object storage) ────────────────────────────────
def _storage_url():
    base = (os.environ.get("INTEGRATION_PROXY_URL") or "").strip() or "https://integrations.emergentagent.com"
    return base.rstrip("/") + "/objstore/api/v1/storage"


def _init(force=False):
    global _storage_key
    if _storage_key and not force:
        return _storage_key
    key = os.environ.get("EMERGENT_LLM_KEY")
    if not key:
        raise BackupStoreError("Off-server storage key is not set up")
    resp = requests.post(f"{_storage_url()}/init", json={"emergent_key": key}, timeout=30)
    if resp.status_code != 200:
        raise BackupStoreError(f"Off-server storage refused to start ({resp.status_code})")
    _storage_key = resp.json()["storage_key"]
    return _storage_key


def _call(method, path, **kw):
    for attempt in range(2):
        resp = requests.request(method, f"{_storage_url()}/objects/{path}", headers={"X-Storage-Key": _init(force=attempt > 0), **kw.pop("headers", {})},
                                timeout=180, **kw)
        if resp.status_code == 404 and attempt == 0 and method == "PUT":
            continue
        if resp.status_code == 503 and attempt == 0:
            continue
        return resp
    return resp


def _put_parts(prefix, blob):
    parts = []
    for i in range(0, max(len(blob), 1), PART):
        chunk = blob[i:i + PART]
        path = f"{prefix}/part-{len(parts) + 1:04d}"
        resp = _call("PUT", path, data=chunk, headers={"Content-Type": "application/octet-stream"})
        if resp.status_code >= 300:
            raise BackupStoreError(f"Off-server copy failed ({resp.status_code})")
        parts.append({"path": resp.json().get("path", path), "size": len(chunk), "sha256": sha256(chunk)})
    return parts


def _get_parts(parts):
    out = []
    for part in parts:
        resp = _call("GET", part["path"])
        if resp.status_code != 200:
            raise BackupStoreError(f"Off-server copy could not be read ({resp.status_code})")
        if sha256(resp.content) != part["sha256"]:
            raise BackupStoreError("Off-server copy is damaged (checksum mismatch)")
        out.append(resp.content)
    return b"".join(out)


def remote_prefix(company_id, day, backup_id):
    return f"{APP_PREFIX}/backups/{company_id}/{day}/{backup_id}"


async def put_remote(prefix, blob):
    return await asyncio.to_thread(_put_parts, prefix, blob)


async def get_remote(parts):
    return await asyncio.to_thread(_get_parts, parts)


async def put_file(path, data: bytes, content_type: str):
    """Single generated file (statements); returns the stored path."""
    def run():
        resp = _call("PUT", path, data=data, headers={"Content-Type": content_type})
        if resp.status_code >= 300:
            raise BackupStoreError(f"Off-server copy failed ({resp.status_code})")
        return resp.json().get("path", path)
    return await asyncio.to_thread(run)


async def get_file(path):
    def run():
        resp = _call("GET", path)
        if resp.status_code != 200:
            raise BackupStoreError(f"Off-server copy could not be read ({resp.status_code})")
        return resp.content
    return await asyncio.to_thread(run)


def new_encryption_key() -> str:
    return base64.urlsafe_b64encode(os.urandom(32)).decode()
