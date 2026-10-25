import os
import time
from typing import Any

import requests
from dotenv import dotenv_values

from .config import BASE_ENV_PATH

BASE_URL = dotenv_values(BASE_ENV_PATH)["REACT_APP_BACKEND_URL"].rstrip("/")


def new_session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def req(session: requests.Session, method: str, path: str, expected: int | tuple[int, ...], **kwargs) -> requests.Response:
    r = session.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    exp = expected if isinstance(expected, tuple) else (expected,)
    if r.status_code not in exp:
        raise AssertionError(f"{method} {path} -> {r.status_code}, expected={exp}, body={r.text[:500]}")
    return r


def _wait_rate_limit(r: requests.Response) -> float:
    ra = r.headers.get("Retry-After")
    if ra and ra.isdigit():
        return float(ra)
    text = r.text or ""
    for tok in text.replace("s", " ").split():
        if tok.isdigit():
            return float(tok)
    return 10.0


def auth_post(path: str, payload: dict[str, Any], spacing_sec: float = 9.2) -> dict[str, Any]:
    session = new_session()
    while True:
        r = session.post(f"{BASE_URL}{path}", json=payload, timeout=120)
        if r.status_code == 429:
            time.sleep(_wait_rate_limit(r))
            continue
        data = r.json()
        time.sleep(spacing_sec)
        return {"status": r.status_code, "json": data, "headers": dict(r.headers)}


def login(company_code: str, phone: str, spacing_sec: float = 9.2) -> requests.Session:
    out = auth_post("/api/auth/login", {"company_code": company_code, "phone": phone}, spacing_sec)
    if out["status"] != 200:
        raise AssertionError(f"login failed {company_code}/{phone}: {out['status']} {out['json']}")
    token = out["json"]["token"]
    s = new_session()
    s.headers.update({"Authorization": f"Bearer {token}"})
    return s


def expect_list_envelope(data: dict[str, Any], allowed: tuple[str, ...]) -> list[dict[str, Any]]:
    for key in allowed:
        if key in data and isinstance(data[key], list):
            return data[key]
    raise AssertionError(f"Unexpected envelope keys={list(data.keys())}; expected one of {allowed}")
