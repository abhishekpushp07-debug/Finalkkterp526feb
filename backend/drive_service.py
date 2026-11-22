"""Company Drive rules: the built-in folders (company sections + one per site), who may open them, and what a file may be.
Owner rule: a site folder opens for whoever has that site; owner and admins open everything."""
import re

from fastapi import HTTPException

from checking_types import sites_of
from deps import raw_db
from documents.images import sniff
from transaction_queries import assert_site_access

# key -> (name, the view right that opens it; None = owner / admin only)
SECTIONS = {"company": ("Company Documents", None), "fd": ("FD", "finance.fd_bg.view"), "bg": ("BG", "finance.fd_bg.view"),
            "loans": ("Loans", "finance.loan.view"), "salary": ("Salary & Staff", "finance.salary.view")}
XLSX, DOCX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
ZIP, OLE = b"PK\x03\x04", b"\xd0\xcf\x11\xe0"
OFFICE = {"xlsx": (XLSX, "excel", ZIP), "xls": ("application/vnd.ms-excel", "excel", OLE), "csv": ("text/csv", "excel", None),
          "docx": (DOCX, "word", ZIP), "doc": ("application/msword", "word", OLE)}
EXTENSIONS = ("jpg", "jpeg", "png", "webp", "gif", "pdf", *OFFICE)
WRONG_TYPE = "Drive me sirf photo, PDF, Excel aur Word file rakhi ja sakti hai"
INACTIVE_NOTE = "Yeh site inactive hai. Iske folder me nayi file nahi judegi; purani files dekhi aur download ki ja sakti hain."
MAX_DEPTH = 8


def is_admin(user):
    return bool(user.get("is_owner") or user.get("is_admin") or user.get("is_super_admin"))


def can_section(user, key):
    perm = SECTIONS[key][1]
    return is_admin(user) or bool(perm and perm in user.get("permission_keys", []))


RIGHTS = {"add": "operations.drive.create", "rename": "operations.drive.edit", "delete": "operations.drive_remove.delete"}


def rights(user):
    """What Role Access gives this person inside the Drive (seeing it at all is checked at the door)."""
    keys = user.get("permission_keys") or []
    boss = bool(user.get("is_owner") or user.get("is_super_admin"))
    return {name: boss or key in keys for name, key in RIGHTS.items()}


def closed_sections(user):
    return [key for key in SECTIONS if not can_section(user, key)]


async def open_roots(user):
    """key -> name of every built-in folder this person may open."""
    names = {key: name for key, (name, _) in SECTIONS.items() if can_section(user, key)}
    names.update({f"site:{s['id']}": s["name"] for s in await visible_sites(user)})
    return names


async def visible_sites(user):
    scope = sites_of(user)
    query = {"company_id": user["company_id"], "is_deleted": {"$ne": True}, **({"id": {"$in": scope}} if scope else {})}
    return await raw_db.sites.find(query, {"_id": 0, "id": 1, "name": 1, "code": 1, "status": 1}).sort("name", 1).to_list(5000)


async def open_root(user, root, write=False):
    """The built-in folder behind a key, after the access rule."""
    if root in SECTIONS:
        if not can_section(user, root):
            raise HTTPException(403, "Yeh folder aapke liye khula nahi hai")
        return {"key": root, "name": SECTIONS[root][0], "kind": "section", "site_id": None, "read_only": False, "note": None}
    if not root.startswith("site:"):
        raise HTTPException(404, "Folder nahi mila")
    site = await raw_db.sites.find_one({"company_id": user["company_id"], "id": root[5:], "is_deleted": {"$ne": True}}, {"_id": 0, "id": 1, "name": 1, "status": 1})
    if not site:
        raise HTTPException(404, "Folder nahi mila")
    assert_site_access(user, site["id"])
    inactive = site.get("status") == "inactive"
    if write and inactive:
        raise HTTPException(409, INACTIVE_NOTE)
    return {"key": root, "name": site["name"], "kind": "site", "site_id": site["id"], "read_only": inactive, "note": INACTIVE_NOTE if inactive else None}


async def folder_of(company_id, root, folder_id):
    folder = await raw_db.drive_folders.find_one({"company_id": company_id, "id": folder_id, "root": root, "is_deleted": {"$ne": True}}, {"_id": 0})
    if not folder:
        raise HTTPException(404, "Folder nahi mila")
    return folder


async def crumbs(company_id, folder):
    """The folder and its parents, top first."""
    path = []
    while folder and len(path) < MAX_DEPTH + 2:
        path.append({"id": folder["id"], "name": folder["name"]})
        folder = await raw_db.drive_folders.find_one({"company_id": company_id, "id": folder.get("parent_id")}, {"_id": 0}) if folder.get("parent_id") else None
    return path[::-1]


def clean_name(name):
    name = re.sub(r"\s+", " ", name).strip()
    if not name or re.search(r'[\\/:*?"<>|\x00-\x1f]', name) or name in (".", ".."):
        raise HTTPException(400, 'Naam me / \\ : * ? " < > | nahi ho sakte')
    return name


def extension(file_name):
    ext = file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""
    if ext not in EXTENSIONS:
        raise HTTPException(400, WRONG_TYPE)
    return ext


def drive_sniff(data, file_name):
    """(content type, extension, kind) from what the file really is, never from what the browser said."""
    try:
        content_type, ext = sniff(data)
        return content_type, ext, "pdf" if ext == "pdf" else "photo"
    except HTTPException:
        pass
    ext = extension(file_name)
    if ext in OFFICE:
        content_type, kind, magic = OFFICE[ext]
        if data[:4] == magic if magic else b"\x00" not in data[:8192]:
            return content_type, ext, kind
    raise HTTPException(400, WRONG_TYPE)
