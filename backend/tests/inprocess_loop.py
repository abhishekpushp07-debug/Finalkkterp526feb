"""One event loop for every in-process (ASGI) test module: the Mongo client stays bound to the first loop it used."""
import asyncio

LOOP = asyncio.new_event_loop()
