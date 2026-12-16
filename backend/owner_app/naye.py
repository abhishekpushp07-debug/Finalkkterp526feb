"""5.2 (owner 2026-12-16): Home's new box "Naye reports" = the 25 after the first 50 (first50.NAYE), the 8 Important ones on top; Important is
also the app's 2nd story ("stories ... usme dalo first ya 2nd me": 2nd, so the story the owner already sees first stays first).
Each line = {report, name} like a Home line (the full entry, with `dikhao`, is in the catalog's `groups`); only what this person may
open; no report = no box and no story."""
from . import first50, registry

STORY_PLACE = 2


def entries(report_id: str, user: dict, lone: set) -> list[dict]:
    """The report itself, or (R-BUG-505) its forms this person may open when the report is closed to him."""
    spec = registry.REPORTS[report_id]
    if spec.get("read") and registry.allowed(user, spec):
        return [{"report": report_id, "name": spec["name"]}]
    return [{"report": v, "name": registry.REPORTS[v]["name"], "form_of": report_id} for v in first50.DIKHAO.get(report_id, ()) if v in lone]


def naye(user: dict) -> dict:
    lone = registry.alone(user, first50.NEW_25)
    groups = [{"key": key, "name": name, "reports": found} for key, name, ids in first50.NAYE
              if (found := [e for rid in ids for e in entries(rid, user, lone)])]
    story = {"place": STORY_PLACE, "name": "Important", "group": "important"} if groups and groups[0]["key"] == "important" else None
    return {"name": "Naye reports", "story": story, "groups": groups}
