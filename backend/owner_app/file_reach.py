"""R-BUG-567 / 584: a kept Excel / PDF is handed out only while the person's reach is the same or wider than when it was made.
Reach = boss (Owner / Super Admin / Admin), every right tick and the sites given. Anything taken away since: no file, the reason, make a new one."""
from fastapi import HTTPException

AGAIN = " Nayi file banaiye (ab jo haq hai usi ke hisaab se banegi)."


def of(user: dict) -> dict:
    boss = bool(user.get("is_owner") or user.get("is_super_admin") or user.get("is_admin"))
    sites = user.get("assigned_site_ids") or []
    return {"boss": boss, "keys": sorted(set(user.get("permission_keys") or [])), "sites": None if boss or not sites else sorted(set(sites))}


def lost(now: dict, then: dict | None) -> str | None:
    """The first thing taken away since the file was made (the Owner and a Super Admin see everything anyway)."""
    reasons = () if now["boss"] else (
        (not then, "Yeh file purane tareeke se bani thi."),
        (bool(then) and then["boss"], "Aapka role badal gaya hai."),
        (bool(then) and bool(set(then["keys"]) - set(now["keys"])), "File banne ke baad aapke kuch haq hata diye gaye hain."),
        (bool(then) and now["sites"] is not None and (then["sites"] is None or bool(set(then["sites"]) - set(now["sites"]))), "Is file ki kisi site ka haq ab aapke paas nahi hai."))
    return next((text for hit, text in reasons if hit), None)


def still(user: dict, doc: dict) -> dict:
    """The kept file's row, or 403 with the reason when the person's reach shrank since it was made."""
    if reason := lost(of(user), doc.get("reach")):
        raise HTTPException(403, reason + AGAIN)
    return doc
