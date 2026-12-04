"""WPT1 Planned vs Achieved / WPT2 Slippage / J28 Progress Tracking.

Physical progress = the work programme's stage-month achieved % (cumulative through the as-of month); site overall = the plain
average of its planned stages (existing rule; stages without a plan, e.g. Unstaged, are not in it). Govt billing % (RA gross
billed ÷ project work order) is shown beside it and never used as progress; any gap between the two is highlighted.
"""
from collections import defaultdict

from financial_report_common import complete, report
from supplier_settlement import money
from wp_sources import as_of_month, load_wp, month_key, pct, today, wp_sites
from rejected_rule import counting

BASIS = ("Physical progress = work programme achieved % (stage-month entries up to the as-of month, cumulative); gap = achieved − planned "
         "in percentage points. Site overall = plain average of its planned stages. Govt billing % = RA gross billed to date ÷ project work "
         "order value — shown beside progress, never used as progress.")


def status(r):
    if r["achieved_cum"] >= 100:
        return "complete"
    if not r["planned_cum"] and not r["achieved_cum"]:
        return "not started"
    return "ahead" if r["gap"] > 0 else "on track" if r["gap"] == 0 else "behind"


def stage_rows(sites, configs, wp, as_of):
    rows, months = [], []
    for site in sites:
        cfg = configs[site["id"]]
        m = as_of_month(cfg, as_of)
        for st in (s for s in wp["stages"] if s["site_id"] == site["id"]):
            plan, ach = wp["plan"].get(st["id"], {}), wp["ach"].get(st["id"], {})
            if not plan:
                continue
            cum_p, cum_a = sum(v for k, v in plan.items() if k <= m), sum(v for k, v in ach.items() if k <= m)
            base = {"site": site["name"], "site_id": site["id"], "stage": st["stage_name"], "stage_id": st["id"]}
            row = {**base, "month": month_key(cfg, m) if m else "Not started", "planned_month": pct(plan.get(m, 0)), "achieved_month": pct(ach.get(m, 0)),
                   "planned_cum": pct(cum_p), "achieved_cum": pct(cum_a), "gap": pct(cum_a - cum_p), "remaining": pct(max(100 - cum_a, 0)),
                   "next_target": pct(plan.get(m + 1, 0)), "last_month": month_key(cfg, max(plan)), "months_left": max(max(plan) - m, 0)}
            row["status"] = status(row)
            rows.append(row)
            run_p = run_a = 0
            for n in range(1, m + 1):
                run_p, run_a = run_p + plan.get(n, 0), run_a + ach.get(n, 0)
                if n in plan or n in ach:
                    months.append({**base, "month_no": n, "month": month_key(cfg, n), "planned": pct(plan.get(n, 0)), "achieved": pct(ach.get(n, 0)),
                                   "planned_cum": pct(run_p), "achieved_cum": pct(run_a), "gap": pct(run_a - run_p),
                                   "entry": "differs" if round(run_a - run_p, 2) else "same"})
    return rows, months


async def billing(user, sites, as_of):
    cid, ids = user["company_id"], [s["id"] for s in sites]
    billed = defaultdict(float)
    for r in await complete("govt_receipts", counting({"company_id": cid, "site_id": {"$in": ids}, "receipt_date": {"$lte": as_of}}),
                            projection={"_id": 0, "site_id": 1, "gross_amount": 1}):
        billed[r["site_id"]] += r.get("gross_amount") or 0
    pids = list({s["project_id"] for s in sites if s.get("project_id")})
    projects = {p["id"]: p for p in await complete("projects", {"company_id": cid, "id": {"$in": pids}})}
    members = defaultdict(int)
    for s in await complete("sites", {"company_id": cid, "project_id": {"$in": pids}, "is_office": {"$ne": True}}, projection={"_id": 0, "project_id": 1}):
        members[s["project_id"]] += 1
    return billed, projects, members


def site_progress(site, stages, billed, projects, members):
    mine = [r for r in stages if r["site_id"] == site["id"]]
    proj = projects.get(site.get("project_id")) or {}
    wo, alone = proj.get("work_order_value") or 0, members.get(site.get("project_id"), 0) == 1
    planned = pct(sum(r["planned_cum"] for r in mine) / len(mine)) if mine else None
    achieved = pct(sum(r["achieved_cum"] for r in mine) / len(mine)) if mine else None
    bill_pct = pct(billed[site["id"]] * 100 / wo) if wo > 0 and alone else None
    gap = pct(achieved - bill_pct) if achieved is not None and bill_pct is not None else None
    basis = "No work order value on the project" if wo <= 0 else "Project work order (this is its only site)" if alone else \
        f"Work order is for the whole project ({members.get(site.get('project_id'), 0)} sites) — see project row"
    return {"site": site["name"], "source_id": site["id"], "project": proj.get("name", "—"), "stages": len(mine),
            "behind": sum(1 for r in mine if r["status"] == "behind"), "planned_cum": planned, "achieved_cum": achieved,
            "gap": pct(achieved - planned) if mine else None, "work_order": money(wo), "billed": money(billed[site["id"]]),
            "billing_pct": bill_pct, "physical_vs_billing": gap, "billing_basis": basis,
            "status": "no plan" if not mine else "behind" if achieved < planned else "ahead" if achieved > planned else "on track",
            "entry": "differs" if gap else "same"}


def project_rows(sites, billed, projects, members):
    rows = []
    for pid, proj in projects.items():
        mine = [s for s in sites if s.get("project_id") == pid]
        total, wo = money(sum(billed[s["id"]] for s in mine)), proj.get("work_order_value") or 0
        whole = len(mine) == members.get(pid, 0)
        rows.append({"project": proj.get("name", ""), "work_order": money(wo), "sites_in_project": members.get(pid, 0), "sites_here": len(mine),
                     "billed": total, "billing_pct": pct(total * 100 / wo) if wo > 0 and whole else None,
                     "status": "no work order" if wo <= 0 else "all sites" if whole else "part of project"})
    return rows


async def progress(user, site_ids=None, as_of=None):
    as_of = as_of or today()
    sites, configs, missing = await wp_sites(user, site_ids)
    wp = await load_wp(user["company_id"], [s["id"] for s in sites])
    stages, months = stage_rows(sites, configs, wp, as_of)
    billed, projects, members = await billing(user, sites, as_of)
    by_site = [site_progress(s, stages, billed, projects, members) for s in sites]
    summary = {"as_of": as_of, "site_count": len(sites), "stage_count": len(stages), "behind_count": sum(r["status"] == "behind" for r in stages),
               "ahead_count": sum(r["status"] == "ahead" for r in stages), "complete_count": sum(r["status"] == "complete" for r in stages),
               "billed_to_date": money(sum(billed.values())), "missing_programme_count": len(missing)}
    if len(by_site) == 1 and by_site[0]["stages"]:  # one site: its overall figures; several sites are never averaged together
        one = by_site[0]
        summary.update({k: one[k] for k in ("planned_cum", "achieved_cum", "gap", "billing_pct", "physical_vs_billing") if one[k] is not None})
    return {"as_of": as_of, "stages": stages, "months": months, "sites": by_site, "projects": project_rows(sites, billed, projects, members),
            "missing": missing, "summary": summary}


async def planned_vs_achieved(user, site_ids=None, as_of=None):
    p = await progress(user, site_ids, as_of)
    return report("Planned vs Achieved", None, p["as_of"], p["summary"], basis=BASIS, stages=p["stages"], months=p["months"],
                  sites=p["sites"], missing_programme=p["missing"])


async def progress_tracking(user, site_ids=None, as_of=None):
    p = await progress(user, site_ids, as_of)
    return report("Progress Tracking", None, p["as_of"], p["summary"], basis=BASIS, sites=p["sites"], stages=p["stages"],
                  projects=p["projects"], missing_programme=p["missing"])


def level(gap):
    return "critical" if gap < -20 else "high" if gap < -10 else "medium" if gap < 0 else "on track"


async def slippage(user, site_ids=None, as_of=None):
    p = await progress(user, site_ids, as_of)
    rows = []
    for r in p["stages"]:
        need = pct(r["remaining"] / r["months_left"]) if r["months_left"] else None
        rows.append({**r, "slip_level": level(r["gap"]) if r["status"] != "complete" else "complete", "needed_per_month": need,
                     "plan_note": "Plan months are over" if not r["months_left"] and r["remaining"] else ""})
    slipping = sorted((r for r in rows if r["gap"] < 0 and r["status"] != "complete"), key=lambda r: r["gap"])
    summary = {**p["summary"], "slipping_count": len(slipping), "critical_count": sum(r["slip_level"] == "critical" for r in slipping),
               "worst_slip": slipping[0]["gap"] if slipping else 0.0}
    return report("Slippage & Critical Stages", None, p["as_of"], summary, slipping=slipping, stages=rows, missing_programme=p["missing"],
                  basis=BASIS + " Level = size of the slip only (critical < −20 pts, high < −10, medium < 0); no stage dependencies are "
                  "recorded, so this is not a critical-path claim. Needed per month = remaining % ÷ plan months left.")
