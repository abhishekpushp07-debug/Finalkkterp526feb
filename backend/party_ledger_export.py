"""Reuse complete export rendering, preserving all rows and source identifiers."""
import re
from access_control.report_export import export_payload


def export_ledger(data, fmt):
    name = data["party"]["name"]
    payload = {"report_name": f"Ledger: {name}", "party": data["party"],
               "filters": data.get("filters_applied", {}), "basis": data.get("basis", "Party statement"),
               "summary": data["summary"], "entries": data["entries"]}
    if "reconciliation" in data:
        proof = dict(data["reconciliation"])
        references = proof.pop("source_ids", [])
        payload["reconciliation"] = [proof]
        # One row per identifier: no oversized PDF cell or Excel cell truncation.
        payload["reconciliation_sources"] = [{"source_id": identifier} for identifier in references]
    if data.get("missing_history"):
        payload["missing_history"] = data["missing_history"]
    filename = "Ledger_" + re.sub(r"[^a-zA-Z0-9_-]", "_", name)[:80]
    return export_payload(payload, filename, fmt)