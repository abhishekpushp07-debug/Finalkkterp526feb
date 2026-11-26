"""One event loop for in-process async test helpers (the Motor client binds to the first loop it runs on)."""
import asyncio

LOOP = asyncio.new_event_loop()
