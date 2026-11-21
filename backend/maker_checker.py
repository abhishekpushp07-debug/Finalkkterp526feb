"""Maker-checker (owner rule 2026-11-22): the person who made or last changed an entry never checks it; another person does."""
from fastapi import HTTPException

MESSAGE = "Yeh entry aapne banayi ya badli hai. Apni entry khud check nahi hoti — koi doosra check karega."


def makers(doc):
    return {doc.get("created_by"), doc.get("updated_by")} - {None, "", "system"}


def assert_not_maker(user, doc):
    if user.get("id") in makers(doc or {}):
        raise HTTPException(403, MESSAGE)
