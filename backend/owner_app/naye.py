"""5.2 (owner 2026-12-16): Home's new box "Naye reports" = the 25 after the first 50 (first50.NAYE), the 8 Important ones on top (5.5: then the
30 "Aur kaam ki reports", first50.AUR); Important is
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
    """5.5: the 30 follow the 25 as more groups of the same box, each group saying its part (`box`), so an app that shows `groups` shows them too."""
    lone = registry.alone(user, first50.NEW_25 + first50.NEW_30)
    parts = [(box, group) for box, groups in (("Naye reports", first50.NAYE), ("Aur kaam ki reports", first50.AUR)) for group in groups]
    groups = [{"key": key, "name": name, "box": box, "reports": found} for box, (key, name, ids) in parts
              if (found := [e for rid in ids for e in entries(rid, user, lone)])]
    story = {"place": STORY_PLACE, "name": "Important", "group": "important"} if groups and groups[0]["key"] == "important" else None
    return {"name": "Naye reports", "story": story, "groups": groups}
