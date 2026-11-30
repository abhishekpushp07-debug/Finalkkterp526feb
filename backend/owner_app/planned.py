"""Reports of the owner's list whose pipeline is not built yet. Each line here becomes a full report module; when it is built, its line is removed.
The App Agent guide prints these too, marked "abhi baaki", so the whole report list is visible from the first day."""
from .kit import F

SITES = F("sites", "Sites", "multi", "sites")
DATES = [F("date_from", "From", "date"), F("date_to", "To", "date")]
TYPES = F("party_types", "Individual types", "multi", "party-types")
PARTIES = F("parties", "Individuals", "multi", "parties")


def plan(report_id, group, name, website, source, filters, levels, meaning, intent):
    return {"id": report_id, "group": group, "name": name, "website": website, "source": source, "rights": [], "filters": filters, "levels": levels,
            "meaning": meaning, "intent": intent, "understand": "Pipeline banne par likha jayega.", "errors": "Pipeline banne par likha jayega."}


REPORTS = []   # every report of the owner's list is built
