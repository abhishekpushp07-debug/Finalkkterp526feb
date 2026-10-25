"""Module-level permission gates, applied before financial command execution."""
from fastapi import Depends, HTTPException, Request

from deps import get_current_user


def check(user, permission):
    if not (user.get("is_owner") or user.get("is_admin") or permission in user.get("permissions", [])):
        raise HTTPException(403, "You do not have permission for this financial action")


async def salary_access(request: Request, user: dict = Depends(get_current_user)):
    check(user, "salary_view" if request.method in {"GET", "HEAD"} else "salary_create")


async def p2_access(request: Request, user: dict = Depends(get_current_user)):
    check(user, "p2_view" if request.method in {"GET", "HEAD"} else "p2_manage")


async def fd_bg_access(request: Request, user: dict = Depends(get_current_user)):
    section = request.url.path.split("/fd-bg/", 1)[-1].split("/", 1)[0]
    modules = [section] if section in {"fd", "bg"} else ["fd", "bg"]
    action = "view" if request.method in {"GET", "HEAD"} else "manage"
    for module in modules:
        check(user, f"{module}_{action}")