"""Shared auth helper for paced, cached login sessions across pytest modules."""

from __future__ import annotations

import os
import re
import time
from pathlib import Path
from threading import Lock

import requests
from dotenv import dotenv_values


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MAX_WAIT_SECONDS = int(os.environ.get("AUTH_MAX_WAIT_SECONDS", "300"))
# Test harness only: the old helpers accepted a spacing argument but discarded
# it. Respect the real auth limit instead of relaxing it or spoofing client IPs.
LOGIN_INTERVAL_SECONDS = 9.2

_CACHE: dict[tuple[str, str], requests.Session] = {}
_LOCK = Lock()
_NEXT_LOGIN_AT = time.monotonic() + LOGIN_INTERVAL_SECONDS


def _new_session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _retry_after_seconds(resp: requests.Response) -> float:
    hdr = (resp.headers or {}).get("Retry-After")
    if hdr and str(hdr).strip().isdigit():
        return max(1.0, float(hdr))
    text = (resp.text or "").replace("s", " ")
    for tok in text.split():
        if tok.isdigit():
            return max(1.0, float(tok))
    return 10.0


def preview_pin() -> str:
    """Sign-in PIN of the fictional preview accounts: env TEST_LOGIN_PIN, else the TEST_LOGIN_PIN line in test_credentials.md."""
    pin = os.environ.get("TEST_LOGIN_PIN", "")
    if not pin:
        found = re.search(r"TEST_LOGIN_PIN\s*[:=]\s*`?(\d{4})`?", Path("/app/memory/test_credentials.md").read_text())
        pin = found.group(1) if found else ""
    if not pin:
        raise AssertionError("TEST_LOGIN_PIN is not set (env or /app/memory/test_credentials.md)")
    return pin


def login_session(company_code: str, phone: str) -> requests.Session:
    """Login once per actor and reuse in-memory session across modules/process run."""
    global _NEXT_LOGIN_AT
    key = (company_code, phone)
    # Serialize real logins and the cache check so concurrent fixture setup also
    # cannot issue duplicate credentials requests. Tokens remain memory-only.
    with _LOCK:
        cached = _CACHE.get(key)
        if cached is not None:
            return cached
        s = _new_session()
        waited = 0.0
        while True:
            time.sleep(max(0, _NEXT_LOGIN_AT - time.monotonic()))
            _NEXT_LOGIN_AT = time.monotonic() + LOGIN_INTERVAL_SECONDS
            resp = s.post(
                f"{BASE_URL}/api/auth/login",
                json={"company_code": company_code, "phone": phone, "pin": preview_pin()},
                timeout=120,
            )
            if resp.status_code == 200 and resp.json().get("pin_step") == "create":
                # A fictional account that has no PIN yet makes the test PIN the normal way (same pacing as a login).
                time.sleep(max(0, _NEXT_LOGIN_AT - time.monotonic()))
                _NEXT_LOGIN_AT = time.monotonic() + LOGIN_INTERVAL_SECONDS
                resp = s.post(
                    f"{BASE_URL}/api/auth/pin/create",
                    json={"company_code": company_code, "phone": phone, "pin": preview_pin(), "confirm_pin": preview_pin()},
                    timeout=120,
                )
            if resp.status_code == 200:
                token = resp.json()["token"]
                s.headers.update({"Authorization": f"Bearer {token}"})
                _CACHE[key] = s
                return s
            if resp.status_code == 429:
                wait_for = _retry_after_seconds(resp)
                if waited + wait_for > MAX_WAIT_SECONDS:
                    raise AssertionError(
                        f"login blocked by rate limiter beyond {MAX_WAIT_SECONDS}s for {company_code}/{phone}; "
                        "stop run for this suite"
                    )
                time.sleep(wait_for)
                waited += wait_for
                continue
            raise AssertionError(f"login failed {company_code}/{phone}: {resp.status_code} {resp.text[:300]}")
