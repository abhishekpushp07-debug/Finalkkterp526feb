"""R-BUG-567 / 584 / 590: a kept Excel / PDF is handed out only while the person's reach is the same or wider than when it was made.
Reach = Owner / Super Admin, every right tick, the sites given and the wallets (and wallet balances) given. Anything taken away since:
no file, the reason, make a new one."""
from fastapi import HTTPException

AGAIN = " Nayi file banaiye (ab jo haq hai usi ke hisaab se banegi)."


async def of(user: dict) -> dict:
    """Read fresh (not the request's wallet memo): a background job reads it again when its work ends."""
    from deps import raw_db
    boss = bool(user.get("is_owner") or user.get("is_super_admin"))
    row = {} if boss else await raw_db.wallet_access.find_one({"company_id": user["company_id"], "user_id": user["id"]}, {"_id": 0}) or {}
    use = set(row.get("wallet_ids") or [])
    sites, wallets = user.get("assigned_site_ids") or [], None if boss else {"use": use, "balance": use & set(row.get("balance_wallet_ids") or [])}
    return {"boss": boss, "keys": sorted(set(user.get("permission_keys") or [])), "sites": None if boss or user.get("is_admin") or not sites else sorted(set(sites)),
            "wallets": None if wallets is None else {k: sorted(v) for k, v in wallets.items()}}


async def live(reader: object) -> dict:
    """R-BUG-594 / 602: the reach as it is now (the person's rights read again past the request's memo, as the report's own reads did)."""
    me = await reader.get("/api/auth/me", fresh=True)
    return await of({**me["user"], "company_id": me["company"]["id"]})


def join(a: list | None, b: list | None) -> list | None:
    return None if a is None or b is None else sorted(set(a) | set(b))


def widest(a: dict, b: dict) -> dict:
    """The wider of the reach at the start and at the end of the work: a right that was there for either stays needed for the file."""
    wallets = None if a["wallets"] is None or b["wallets"] is None else {k: join(a["wallets"][k], b["wallets"][k]) for k in ("use", "balance")}
    return {"boss": a["boss"] or b["boss"], "keys": join(a["keys"], b["keys"]), "sites": join(a["sites"], b["sites"]), "wallets": wallets}


def fewer(then: dict | None, now: dict | None) -> bool:
    """A list given then has something the list given now has not (None = everything)."""
    return now is not None and (then is None or bool(set(then) - set(now)))


def lost(now: dict, then: dict | None) -> str | None:
    """The first thing taken away since the file was made (the Owner and a Super Admin see everything anyway)."""
    was = then or {}
    reasons = () if now["boss"] else (
        (not then, "Yeh file purane tareeke se bani thi."),
        (bool(then) and then["boss"], "Aapka role badal gaya hai."),
        (bool(then) and bool(set(then["keys"]) - set(now["keys"])), "File banne ke baad aapke kuch haq hata diye gaye hain."),
        (bool(then) and fewer(was.get("sites"), now["sites"]), "Is file ki kisi site ka haq ab aapke paas nahi hai."),
        (bool(then) and any(fewer((was.get("wallets") or {}).get(k), now["wallets"][k]) for k in ("use", "balance")), "Kisi wallet ya uske balance ka haq ab aapke paas nahi hai."))
    return next((text for hit, text in reasons if hit), None)


async def still(user: dict, doc: dict) -> dict:
    """The kept file's row, or 403 with the reason when the person's reach shrank since it was made."""
    if reason := lost(await of(user), doc.get("reach")):
        raise HTTPException(403, reason + AGAIN)
    return doc
