"""
STEP 9I — Heavy Report Query Budget Guardrails
Feature flag: hint_v1 (budget logging always active for HEAVY; blocking only behind flag on app-api)

Tracks query_count and db_time_ms per request for HEAVY endpoints.
Logs WARN if over budget. Optional blocking on app-api for absurd overruns.
"""
import time
import logging
from functools import wraps

logger = logging.getLogger("budget")

# Budget definitions per endpoint class
# LIGHT: < 5 queries, < 50ms db time
# MED: < 15 queries, < 200ms db time
# HEAVY: < 40 queries, < 500ms db time
# ULTRA: < 80 queries, < 2000ms db time (company reports)
BUDGET_CLASSES = {
    "LIGHT": {"max_queries": 5, "max_db_ms": 50},
    "MED": {"max_queries": 15, "max_db_ms": 200},
    "HEAVY": {"max_queries": 40, "max_db_ms": 500},
    "ULTRA": {"max_queries": 80, "max_db_ms": 2000},
}

# Endpoint → budget class mapping (heaviest endpoints)
ENDPOINT_BUDGETS = {
    "/api/dashboard/analytics": "HEAVY",
    "/api/dashboard/stats": "MED",
    "/api/kpi/pack": "MED",
    "/api/checking/pending": "MED",
    "/api/reports/dues-summary": "HEAVY",
    "/api/outstanding/receivables": "HEAVY",
    "/api/outstanding/payables": "HEAVY",
    "/api/reports/financial/summary": "ULTRA",
    "/api/reports/profitability": "ULTRA",
    "/api/reports/project/overview": "HEAVY",
    "/api/reports/project/cost": "ULTRA",
    "/api/reports/weekly-summary": "HEAVY",
    "/api/reports/monthly-review": "HEAVY",
    "/api/ceo/overview": "ULTRA",
}


class BudgetTracker:
    """Per-request budget tracker. Create at request start, check at end."""

    __slots__ = ("endpoint", "budget_class", "query_count", "db_ms", "start_time", "request_id")

    def __init__(self, endpoint: str, request_id: str = ""):
        self.endpoint = endpoint
        self.budget_class = ENDPOINT_BUDGETS.get(endpoint, "MED")
        self.query_count = 0
        self.db_ms = 0.0
        self.start_time = time.perf_counter()
        self.request_id = request_id

    def record_query(self, ms: float):
        self.query_count += 1
        self.db_ms += ms

    def check(self, service_role: str = "ERP_API") -> dict:
        """Check budget and log if exceeded. Returns status dict."""
        limits = BUDGET_CLASSES.get(self.budget_class, BUDGET_CLASSES["MED"])
        total_ms = (time.perf_counter() - self.start_time) * 1000

        over_queries = self.query_count > limits["max_queries"]
        over_db_ms = self.db_ms > limits["max_db_ms"]

        result = {
            "endpoint": self.endpoint,
            "budget_class": self.budget_class,
            "query_count": self.query_count,
            "db_ms": round(self.db_ms, 1),
            "total_ms": round(total_ms, 1),
            "limits": limits,
            "over_queries": over_queries,
            "over_db_ms": over_db_ms,
            "pass": not (over_queries or over_db_ms),
        }

        if over_queries or over_db_ms:
            logger.warning(
                f"BUDGET_WARN|{self.request_id}|{service_role}|{self.endpoint}|"
                f"class={self.budget_class}|queries={self.query_count}/{limits['max_queries']}|"
                f"db_ms={self.db_ms:.0f}/{limits['max_db_ms']}|total={total_ms:.0f}ms"
            )
        return result


def get_budget_summary() -> dict:
    """Return budget class definitions and endpoint mappings for observability."""
    return {
        "classes": BUDGET_CLASSES,
        "endpoint_map": ENDPOINT_BUDGETS,
    }
