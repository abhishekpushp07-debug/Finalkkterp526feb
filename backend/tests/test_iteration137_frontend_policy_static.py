"""Iteration137: static frontend policy coverage checks against mounted routes + backend catalog."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from dotenv import dotenv_values

from auth_session_helper import login_session


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
APP_JS = Path("/app/frontend/src/App.js")
PAGE_POLICIES_JS = Path("/app/frontend/src/services/pagePolicies.js")


def _request(session, method: str, path: str, **kwargs):
    return session.request(method, f"{BASE_URL}{path}", timeout=60, **kwargs)


def _mounted_company_routes() -> set[str]:
    src = APP_JS.read_text(encoding="utf-8")
    routes = set(re.findall(r'<Route\s+path="([^"]+)"', src))
    ignored = {
        "*", "/",
        "login", "/login",
        "signup/company", "/signup/company",
        "signup/employee", "/signup/employee",
        "ceo", "/ceo",
        "alerts", "broadcasts", "companies", "company/:companyId", "support", "reports",
    }
    out = set()
    for path in routes:
        if path in ignored or path.startswith("ceo") or path.startswith("/ceo"):
            continue
        if path == "":
            continue
        normalized = path if path.startswith("/") else f"/{path}"
        out.add(normalized)
    return out


def _policy_paths_and_resources():
    src = PAGE_POLICIES_JS.read_text(encoding="utf-8")
    specs = re.findall(r"\['([^']+)'\s*,\s*(\[[^\]]+\]|'[^']+')", src)
    policy_paths = set()
    resource_tokens = set()
    for paths, resources in specs:
        for p in paths.split("|"):
            policy_paths.add(f"/{p}")
        if resources.startswith("["):
            resource_tokens.update(re.findall(r"'([^']+)'", resources))
        else:
            resource_tokens.add(resources.strip("'"))
    policy_paths.add("/reports/hub")
    resource_tokens = {r for r in resource_tokens if "." in r}
    return policy_paths, resource_tokens


@pytest.fixture(scope="module")
def owner_session():
    # Module: owner auth for backend permission catalog read.
    return login_session("XX0000", "1")


def test_frontend_routes_all_have_page_policy_mapping_and_known_resources(owner_session):
    # Module: mounted company routes must map to explicit pagePolicies and catalog resources.
    mounted = _mounted_company_routes()
    policy_paths, resources = _policy_paths_and_resources()

    missing_policy_paths = sorted(path for path in mounted if path not in policy_paths)
    assert not missing_policy_paths, f"Mounted routes missing pagePolicies mapping: {missing_policy_paths}"

    cat = _request(owner_session, "GET", "/api/access-control/catalog")
    assert cat.status_code == 200, cat.text[:400]
    keys = {row["key"] for row in cat.json().get("permissions", [])}

    missing_resources = []
    for resource in sorted(resources):
        if not any(key.startswith(f"{resource}.") for key in keys):
            missing_resources.append(resource)

    assert not missing_resources, f"pagePolicies resources missing in backend catalog: {missing_resources}"
