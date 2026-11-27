"""One event loop for every in-process (ASGI) test module: the Mongo client stays bound to the first loop it used."""
import asyncio
import sys

# one loop per test process even when this file is imported under two names (tests.x / x) or by both helpers
if not hasattr(sys, "_erp_test_loop"):
    sys._erp_test_loop = asyncio.new_event_loop()
LOOP = sys._erp_test_loop
