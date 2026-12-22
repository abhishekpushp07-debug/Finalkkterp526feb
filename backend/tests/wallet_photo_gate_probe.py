"""Wallet photo wall (documents/reach.wallet_gate) against the preview DB, read-only: who may see / add wallet photos."""
import asyncio

from fastapi import HTTPException

from deps import db
from documents.reach import wallet_gate


async def verdict(user, entity, need):
    try:
        await wallet_gate(user, "roznamcha_entries", entity, need)
        return "allow"
    except HTTPException as exc:
        return exc.status_code


async def main():
    company = await db.companies.find_one({"code": "WA2606"}, {"_id": 0, "id": 1})
    grant = await db.wallet_access.find_one({"company_id": company["id"], "wallet_ids.0": {"$exists": True}}, {"_id": 0})
    given = grant["wallet_ids"][0]
    other = await db.roznamcha_wallets.find_one({"company_id": company["id"], "id": {"$nin": grant["wallet_ids"]}, "is_factory_cash": {"$ne": True}}, {"_id": 0, "id": 1})
    factory = await db.roznamcha_wallets.find_one({"company_id": company["id"], "is_factory_cash": True}, {"_id": 0, "id": 1})
    base = {"company_id": company["id"], "permission_keys": []}
    stranger = {**base, "id": "nobody"}
    granted = {**base, "id": grant["user_id"]}
    checker = {**base, "id": "checker-x", "permission_keys": ["workflow.checking.view"]}
    on_other = {"wallet_id": other["id"], "created_by": "someone"}
    on_given = {"wallet_id": given, "created_by": "someone"}
    cases = [("stranger view other wallet", stranger, on_other, "view", 404), ("stranger add other wallet", stranger, on_other, "add", 404),
             ("granted view own wallet", granted, on_given, "view", "allow"), ("granted add own wallet", granted, on_given, "add", "allow"),
             ("granted view other wallet", granted, on_other, "view", 404),
             ("checker view other wallet", checker, on_other, "view", "allow"), ("checker add other wallet", checker, on_other, "add", 404),
             ("maker view own entry", stranger, {**on_other, "created_by": "nobody"}, "view", "allow"),
             ("owner view", {**stranger, "is_owner": True}, on_other, "view", "allow"),
             ("maker view own entry in Factory Cash", stranger, {"wallet_id": factory["id"], "created_by": "nobody"}, "view", 404)]
    bad = 0
    for name, user, entity, need, want in cases:
        got = await verdict(user, entity, need)
        bad += got != want
        print("PASS" if got == want else "FAIL", name, got)
    print("ALL PASS" if not bad else f"{bad} FAILED")


if __name__ == "__main__":
    asyncio.run(main())
