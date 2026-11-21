"""Seeders and in-process test runners write fictional data: off unless a test server opts in."""
import os
from fastapi import HTTPException


def require_test_tools():
    if os.environ.get("ENABLE_TEST_TOOLS") != "1":
        raise HTTPException(403, "Test tools are switched off on this server. Real company data is never seeded or test-run here.")
