"""
Salary CTC (Cost to Company) Reports — 3 reports.
CTC = Gross + Employer PF (12%) + Employer ESI (3.25%) per staff.
"""
from fastapi import APIRouter, Depends, Query
from typing import Optional
from collections import defaultdict

from deps import db, get_current_user

router = APIRouter(prefix="/api/salary-v2/ctc-reports", tags=["Salary CTC"])

EMPLOYER_PF_PCT = 12.0
EMPLOYER_ESI_PCT = 3.25

async def _get_slips(cid, site_id=None, staff_id=None, month=None, date_from=None, date_to=None, designation=None, payment_status=None):
    q = {"company_id": cid}
    if month: q["month"] = month
    if designation: q["designation"] = designation
    if payment_status: q["payment_status"] = payment_status
    if staff_id:
        ids = [s.strip() for s in staff_id.split(",") if s.strip()]
        q["staff_id"] = {"$in": ids} if len(ids) > 1 else ids[0]
    if site_id:
        q["site_costs.site_id"] = {"$in": [s.strip() for s in site_id.split(",") if s.strip()]} if "," in (site_id or "") else site_id
    slips = await db.salary_slips.find(q, {"_id": 0}).sort("month", -1).to_list(50000)
    # Date range filter on month
    if date_from:
        slips = [s for s in slips if s.get("month", "") >= date_from[:7]]
    if date_to:
        slips = [s for s in slips if s.get("month", "") <= date_to[:7]]
    return slips

def calc_ctc(slip):
    gross = slip.get("gross", 0)
    base = slip.get("base_salary", 0)
    emp_pf = base * EMPLOYER_PF_PCT / 100 if slip.get("staff_pf_enabled", True) else 0
    emp_esi = base * EMPLOYER_ESI_PCT / 100 if slip.get("staff_esi_enabled", False) else 0
    return round(gross + emp_pf + emp_esi, 2)

async def _enrich_slips(cid, slips):
    """Add staff PF/ESI flags to slips for CTC calculation."""
    staff_ids = list(set(s.get("staff_id") for s in slips if s.get("staff_id")))
    staff_map = {}
    if staff_ids:
        staff_docs = await db.salary_staff.find({"company_id": cid, "id": {"$in": staff_ids}}, {"_id": 0, "id": 1, "pf_enabled": 1, "esi_enabled": 1}).to_list(1000)
        staff_map = {s["id"]: s for s in staff_docs}
    for s in slips:
        sf = staff_map.get(s.get("staff_id"), {})
        s["staff_pf_enabled"] = sf.get("pf_enabled", False)
        s["staff_esi_enabled"] = sf.get("esi_enabled", False)
    return slips

@router.get("/site-wise")
async def ctc_site_wise(site_id: Optional[str] = None, staff_id: Optional[str] = None,
                         month: Optional[str] = None, date_from: Optional[str] = None,
                         date_to: Optional[str] = None, designation: Optional[str] = None,
                         payment_status: Optional[str] = None,
                         user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    slips = await _get_slips(cid, site_id, staff_id, month, date_from, date_to, designation, payment_status)
    slips = await _enrich_slips(cid, slips)
    
    by_site = defaultdict(lambda: {"gross": 0, "emp_pf": 0, "emp_esi": 0, "ctc": 0, "staff_set": set(), "slips": 0})
    total_ctc = 0; total_gross = 0; total_pf = 0; total_esi = 0
    for s in slips:
        ctc = calc_ctc(s)
        base = s.get("base_salary", 0)
        emp_pf = base * EMPLOYER_PF_PCT / 100 if s.get("staff_pf_enabled") else 0
        emp_esi = base * EMPLOYER_ESI_PCT / 100 if s.get("staff_esi_enabled") else 0
        total_ctc += ctc; total_gross += s.get("gross", 0); total_pf += emp_pf; total_esi += emp_esi
        for sc in s.get("site_costs", []):
            pct = sc.get("allocation_pct", 100) / 100
            by_site[sc.get("site_name", "?")]["gross"] += s.get("gross", 0) * pct
            by_site[sc.get("site_name", "?")]["emp_pf"] += emp_pf * pct
            by_site[sc.get("site_name", "?")]["emp_esi"] += emp_esi * pct
            by_site[sc.get("site_name", "?")]["ctc"] += ctc * pct
            by_site[sc.get("site_name", "?")]["staff_set"].add(s.get("staff_id"))
            by_site[sc.get("site_name", "?")]["slips"] += 1
    data = [{"site": k, "gross": round(v["gross"], 2), "employer_pf": round(v["emp_pf"], 2), "employer_esi": round(v["emp_esi"], 2), "ctc": round(v["ctc"], 2), "staff_count": len(v["staff_set"]), "slips": v["slips"]} for k, v in sorted(by_site.items(), key=lambda x: x[1]["ctc"], reverse=True)]
    return {
        "report_name": "Site-wise Salary Cost to Company",
        "tiles": {"total_ctc": round(total_ctc, 2), "total_gross": round(total_gross, 2), "total_employer_pf": round(total_pf, 2), "total_employer_esi": round(total_esi, 2), "total_staff": len(set(s.get("staff_id") for s in slips))},
        "data": data,
    }

@router.get("/month-wise")
async def ctc_month_wise(site_id: Optional[str] = None, staff_id: Optional[str] = None,
                          date_from: Optional[str] = None, date_to: Optional[str] = None,
                          designation: Optional[str] = None, payment_status: Optional[str] = None,
                          user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    slips = await _get_slips(cid, site_id, staff_id, None, date_from, date_to, designation, payment_status)
    slips = await _enrich_slips(cid, slips)
    
    by_month = defaultdict(lambda: {"gross": 0, "emp_pf": 0, "emp_esi": 0, "ctc": 0, "staff_set": set()})
    for s in slips:
        m = s.get("month", "?")
        ctc = calc_ctc(s)
        base = s.get("base_salary", 0)
        by_month[m]["gross"] += s.get("gross", 0)
        by_month[m]["emp_pf"] += base * EMPLOYER_PF_PCT / 100 if s.get("staff_pf_enabled") else 0
        by_month[m]["emp_esi"] += base * EMPLOYER_ESI_PCT / 100 if s.get("staff_esi_enabled") else 0
        by_month[m]["ctc"] += ctc
        by_month[m]["staff_set"].add(s.get("staff_id"))
    data = [{"month": k, "gross": round(v["gross"], 2), "employer_pf": round(v["emp_pf"], 2), "employer_esi": round(v["emp_esi"], 2), "ctc": round(v["ctc"], 2), "staff_count": len(v["staff_set"])} for k, v in sorted(by_month.items())]
    total_ctc = sum(d["ctc"] for d in data)
    return {"report_name": "Month-wise Salary Cost to Company", "tiles": {"total_ctc": round(total_ctc, 2), "months": len(data)}, "data": data}

@router.get("/period-wise")
async def ctc_period_wise(site_id: Optional[str] = None, staff_id: Optional[str] = None,
                           date_from: Optional[str] = None, date_to: Optional[str] = None,
                           designation: Optional[str] = None, payment_status: Optional[str] = None,
                           user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    slips = await _get_slips(cid, site_id, staff_id, None, date_from, date_to, designation, payment_status)
    slips = await _enrich_slips(cid, slips)
    
    total_ctc = 0; total_gross = 0; total_pf = 0; total_esi = 0
    by_site = defaultdict(float)
    by_staff = defaultdict(float)
    for s in slips:
        ctc = calc_ctc(s)
        base = s.get("base_salary", 0)
        emp_pf = base * EMPLOYER_PF_PCT / 100 if s.get("staff_pf_enabled") else 0
        emp_esi = base * EMPLOYER_ESI_PCT / 100 if s.get("staff_esi_enabled") else 0
        total_ctc += ctc; total_gross += s.get("gross", 0); total_pf += emp_pf; total_esi += emp_esi
        by_staff[s.get("staff_name", "?")] += ctc
        for sc in s.get("site_costs", []):
            by_site[sc.get("site_name", "?")] += ctc * sc.get("allocation_pct", 100) / 100
    return {
        "report_name": "Period-wise Salary Cost to Company",
        "tiles": {"total_ctc": round(total_ctc, 2), "total_gross": round(total_gross, 2), "total_employer_pf": round(total_pf, 2), "total_employer_esi": round(total_esi, 2), "period": f"{date_from or 'start'} to {date_to or 'now'}", "staff_count": len(by_staff), "months": len(set(s.get("month") for s in slips))},
        "by_site": [{"site": k, "ctc": round(v, 2)} for k, v in sorted(by_site.items(), key=lambda x: x[1], reverse=True)],
        "by_staff": [{"staff": k, "ctc": round(v, 2)} for k, v in sorted(by_staff.items(), key=lambda x: x[1], reverse=True)],
    }

@router.get("/catalog")
async def catalog(user: dict = Depends(get_current_user)):
    return {"reports": [
        {"id": 1, "name": "Site-wise Salary Cost to Company", "endpoint": "/site-wise"},
        {"id": 2, "name": "Month-wise Salary Cost to Company", "endpoint": "/month-wise"},
        {"id": 3, "name": "Period-wise Salary Cost to Company", "endpoint": "/period-wise"},
    ]}
