"""W-29 (App Agent, 16 Dec 2026): a person whose website role opens no report (a Site Supervisor with only challan rights) gets 0 reports on the
phone, exactly like the website's Reports menu. The catalog then says why in plain words, so the screen is never just empty."""


def reason(user: dict, groups: list) -> dict | None:
    if user.get("is_owner") or user.get("is_super_admin") or any(g["reports"] for g in groups):
        return None
    roles = ", ".join(r["name"] for r in user.get("roles") or [] if isinstance(r, dict) and r.get("name")) or "aapka role"
    return {"text": f"Aapke role ({roles}) me website par koi report dekhne ka haq nahi hai, isliye app me bhi koi report nahi dikhti.",
            "fix": "Owner website par Roles me is role ko report dekhne ka haq de sakte hain. Haq milte hi reports yahan aa jayengi."}
