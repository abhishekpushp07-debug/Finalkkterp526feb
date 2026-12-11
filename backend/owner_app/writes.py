"""Pipeline v4: the only website saves a linked phone's session may make, always through the pipeline's own door (Create, photos, Checking,
Universal Report files). Every other website change (Settings, edit, delete, cancel) stays closed to the phone."""
import re

ALLOWED = [(method, re.compile(pattern)) for method, pattern in (
    ("POST", r"/api/universal-report/estimate"), ("POST", r"/api/universal-report/jobs"), ("POST", r"/api/universal-report/jobs/[^/]+/files/[a-z]+"),
    ("POST", r"/api/challans"), ("POST", r"/api/bills"), ("POST", r"/api/payments"), ("POST", r"/api/expenses"), ("POST", r"/api/govt-receipts"),
    ("POST", r"/api/p2/deals"), ("POST", r"/api/p2/receipts"),
    ("POST", r"/api/documents/entries/[a-z0-9_]+/[^/]+/uploads"), ("PUT", r"/api/documents/uploads/[^/]+/chunks/\d+"),
    ("POST", r"/api/documents/uploads/[^/]+/complete"),
    ("POST", r"/api/checking/[a-z0-9_-]+/[^/]+/open"), ("POST", r"/api/checking/[a-z0-9_-]+/[^/]+/verify"),
)]


def allowed(method, path):
    return method in ("GET", "HEAD") or any(method == m and rx.fullmatch(path or "") for m, rx in ALLOWED)
