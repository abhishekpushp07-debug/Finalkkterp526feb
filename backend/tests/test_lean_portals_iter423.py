"""Lean audit Phase 2 pocket A2 (2026-12-06): the outside doors stay inside their walls.
Client Portal (Owner preview session): every ticked report + tap level has no other site / entry / PII / internal column; the client
token opens no website route and writes nothing. CA sign-in (ca_only): only the Audit (CA) book, only inside the shared period.
(The CA secret-link sweep is `portal_privacy.py ca ST7301`: it makes one link and switches it Off, so it is not run here.)"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools", "lean"))


def test_client_portal_walls():
    import portal_privacy
    assert portal_privacy.main(["client", "FU1750"]) == 0


def test_ca_sign_in_walls():
    import portal_privacy
    assert portal_privacy.main(["calogin", "WA2606"]) == 0
