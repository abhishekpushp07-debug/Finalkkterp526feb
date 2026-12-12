"""Pipeline v4: the only website saves a linked phone's session may make, always through the pipeline's own door (Create, photos, Checking,
Universal Report files). Every other website change (Settings, edit, delete, cancel) stays closed to the phone."""
import re

ALLOWED = [(method, re.compile(pattern)) for method, pattern in (
    ("POST", r"/api/universal-report/estimate"), ("POST", r"/api/universal-report/jobs"), ("POST", r"/api/universal-report/jobs/[^/]+/files/[a-z]+"),
    ("POST", r"/api/documents/entries/[a-z0-9_]+/[^/]+/uploads"), ("PUT", r"/api/documents/uploads/[^/]+/chunks/\d+"),
    ("POST", r"/api/documents/uploads/[^/]+/complete"),
    ("POST", r"/api/checking/[a-z0-9_-]+/[^/]+/open"), ("POST", r"/api/checking/[a-z0-9_-]+/[^/]+/verify"),
)]


def allowed(method, path):
    from .create import TYPES   # every Create form's own website save path (all 13), so a new form can never be left out
    from .masters import write_paths   # Guide 5.0 App Phase 1: each master's own add / change / band / delete address
    return (method in ("GET", "HEAD") or any(method == m and rx.fullmatch(path or "") for m, rx in ALLOWED)
            or (method == "POST" and any(path == form["path"] for form in TYPES.values()))
            or any(method == m and rx.fullmatch(path or "") for m, rx in write_paths()))
