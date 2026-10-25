"""Process-local startup state plus a bounded, live dependency check.

Never trust a /tmp marker left by another worker or a previous process.
"""
import asyncio


class StartupReadiness:
    def __init__(self, probe_timeout=2.0):
        self.startup_complete = False
        self.reason = "warming_up"
        self.probe_timeout = probe_timeout

    def starting(self):
        self.startup_complete = False
        self.reason = "warming_up"

    def complete(self):
        self.startup_complete = True
        self.reason = None

    def failed(self):
        self.startup_complete = False
        self.reason = "startup_failed"

    def stopping(self):
        self.startup_complete = False
        self.reason = "shutting_down"

    async def check(self, database):
        if not self.startup_complete:
            return {"ready": False, "reason": self.reason}
        try:
            await asyncio.wait_for(database.command("ping"), timeout=self.probe_timeout)
        except Exception:
            return {"ready": False, "reason": "database_unavailable"}
        return {"ready": True}