"""
Other Expenses — Aggregates all non-supplier costs from different modules.
Sources: Daily Kharch, Loan Interest, Salary, Wallet/Roznamcha, P2 Commission, BG Charges.
"""
from fastapi import APIRouter, Depends, Query
from typing import Optional
from collections import defaultdict
from datetime import datetime, timezone

from deps import db, get_current_user
from rejected_rule import counting

router = APIRouter(prefix="/api/other-expenses", tags=["Other Expenses"])


def salary_site_shares(amount, allocs):
    """Paise shares of one payment by staff allocation; the last site takes the rounding remainder (shares sum to the payment)."""
    whole = sum(a.get("allocation_pct", 0) for a in allocs) or 100
    shares, left = {}, round(amount, 2)
    for i, a in enumerate(allocs):
        part = left if i == len(allocs) - 1 else round(amount * a.get("allocation_pct", 0) / whole, 2)
        shares[a.get("site_id", "")] = round(shares.get(a.get("site_id", ""), 0) + part, 2)
        left = round(left - part, 2)
    return shares


@router.get("/summary")
async def other_expenses_summary(
    site_id: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    expense_types: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    now = datetime.now(timezone.utc)
    df = date_from or f"{now.year - 1}-{now.month:02d}-{now.day:02d}"
    dt = date_to or now.strftime("%Y-%m-%d")

    from transaction_queries import site_scope
    from access_control.salary_scope import restricted_salary_sites, salary_payment_pipeline
    # Site-only actors see only their own sites (403 for any other); owners keep the full company view.
    s_ids = site_scope(user, ",".join(x.strip() for x in (site_id or "").split(",") if x.strip()) or None).get("site_id", {}).get("$in", [])
    restricted = bool(restricted_salary_sites(user))
    type_filter = [t.strip() for t in expense_types.split(",") if t.strip()] if expense_types else []

    sites = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)
    site_map = {s["id"]: s["name"] for s in sites}
    filter_sids = s_ids if s_ids else [s["id"] for s in sites]

    results = {}

    # 1. DAILY KHARCH — excludes salary entries (salary is tracked separately below)
    if not type_filter or "daily_kharch" in type_filter:
        eq = {"company_id": cid, "site_id": {"$in": filter_sids},
              "expense_date": {"$gte": df, "$lte": dt},
              "expense_type": {"$ne": "salary"}}   # ← exclude salary to avoid double-count
        expenses = await db.expenses.find(counting(eq), {"_id": 0, "amount": 1, "site_id": 1, "category": 1}).to_list(None)
        by_site = defaultdict(float)
        by_cat  = defaultdict(float)
        total   = 0
        for e in expenses:
            amt = e.get("amount", 0)
            total += amt
            by_site[site_map.get(e.get("site_id", ""), "?")] += amt
            by_cat[e.get("category", "Other")] += amt
        results["daily_kharch"] = {
            "label": "Daily Kharch", "source": "Daily Kharch Module",
            "total": round(total, 2), "count": len(expenses),
            "by_site": [{"site": k, "amount": round(v, 2)} for k, v in sorted(by_site.items(), key=lambda x: x[1], reverse=True)],
            "by_category": [{"category": k, "amount": round(v, 2)} for k, v in sorted(by_cat.items(), key=lambda x: x[1], reverse=True)],
        }

    # 2. LOAN INTEREST — source: sidebar Loans module (loans_v2 + loan_schedule_v2)
    if not type_filter or "loan_interest" in type_filter:
        loan_ids_v2 = [l["id"] for l in await db.loans_v2.find(
            {"company_id": cid, "status": "active", **({"site_id": {"$in": s_ids}} if restricted else {})}, {"_id": 0, "id": 1}
        ).to_list(500)]

        by_lender = defaultdict(float)
        total_interest = 0.0
        schedule_count = 0

        if loan_ids_v2:
            sched_q: dict = {"loan_id": {"$in": loan_ids_v2}}
            if df:
                sched_q["period_end_date"] = {"$gte": df}
            if dt:
                sched_q.setdefault("period_end_date", {})["$lte"] = dt
            schedules = await db.loan_schedule_v2.find(sched_q, {"_id": 0, "loan_id": 1, "interest_due_final": 1}).to_list(None)

            # Build lender name map from loans_v2
            lender_map: dict = {}
            for loan in await db.loans_v2.find({"id": {"$in": loan_ids_v2}}, {"_id": 0, "id": 1, "lender_type": 1, "lender_party_id": 1, "lender_bank_id": 1}).to_list(500):
                lid = loan.get("lender_party_id") or loan.get("lender_bank_id", "")
                lname = "Unknown"
                if loan.get("lender_party_id"):
                    p = await db.parties.find_one({"id": lid}, {"_id": 0, "name": 1})
                    lname = p["name"] if p else "Party"
                elif loan.get("lender_bank_id"):
                    b = await db.bank_accounts.find_one({"id": lid}, {"_id": 0, "bank_name": 1})
                    lname = b["bank_name"] if b else "Bank"
                lender_map[loan["id"]] = lname

            for s in schedules:
                amt = s.get("interest_due_final", 0) or 0
                total_interest += amt
                schedule_count += 1
                by_lender[lender_map.get(s["loan_id"], "Unknown")] += amt

        results["loan_interest"] = {
            "label": "Loan Interest", "source": "Loan Module (loans_v2 / loan_schedule_v2)",
            "total": round(total_interest, 2), "count": schedule_count,
            "by_lender": [{"lender": k, "amount": round(v, 2)} for k, v in sorted(by_lender.items(), key=lambda x: x[1], reverse=True)],
        }

    # 3. SALARY EXPENSE — from Salary Module (salary_payments + site_allocations)
    # NOT from expenses WHERE type='salary' (legacy source)
    if not type_filter or "salary" in type_filter:
        sal_pmt_q: dict = {"company_id": cid, "payment_date": {"$gte": df, "$lte": dt}}
        from rejected_rule import counting
        sal_pmts = await db.salary_payments.aggregate(salary_payment_pipeline(user, counting(sal_pmt_q), share=True) + [
            {"$project": {"_id": 0, "amount": 1, "staff_id": 1, "payment_date": 1}}]).to_list(None)

        # Build staff → site allocation map
        s_ids_in_pmts = {p["staff_id"] for p in sal_pmts if p.get("staff_id")}
        staff_alloc: dict = {}
        if s_ids_in_pmts:
            staff_docs = await db.salary_staff.find(
                {"id": {"$in": list(s_ids_in_pmts)}, "company_id": cid},
                {"_id": 0, "id": 1, "name": 1, "site_allocations": 1}
            ).to_list(500)
            staff_alloc = {s["id"]: s for s in staff_docs}

        sal_by_site: dict = defaultdict(float)
        sal_total = 0.0
        for pmt in sal_pmts:
            amt = pmt.get("amount", 0) or 0
            staff = staff_alloc.get(pmt.get("staff_id", ""))
            allocs = staff.get("site_allocations", []) if staff else []
            # A site's share is measured against the whole allocation, so a site filter never inflates it.
            shares = salary_site_shares(amt, allocs) if allocs else {}
            if s_ids and allocs:
                shares = {k: v for k, v in shares.items() if k in s_ids}
                if not shares:
                    continue   # staff not in selected sites

            if shares:
                for sid_, portion in shares.items():
                    sal_by_site[site_map.get(sid_, "?")] += portion
                    sal_total += portion
            else:
                # No site allocation → company-level
                sal_by_site["Company Level"] += amt
                sal_total += amt

        results["salary"] = {
            "label": "Salary Expense", "source": "Salary Module (salary_payments)",
            "total": round(sal_total, 2), "count": len(sal_pmts),
            "by_site": [{"site": k, "amount": round(v, 2)} for k, v in
                        sorted(sal_by_site.items(), key=lambda x: x[1], reverse=True)],
        }

    # 4. WALLET / ROZNAMCHA EXPENSES
    if not type_filter or "wallet_expense" in type_filter:
        rq = {"company_id": cid, "party_id": {"$in": [None, ""]}}  # owner rule: money given to a party from a wallet is a payment, not an expense
        if s_ids:
            rq["site_id"] = {"$in": s_ids}
        roz_expenses = await db.roznamcha_expenses.find(counting(rq), {"_id": 0, "amount": 1, "site_id": 1, "category": 1, "entry_date": 1, "expense_date": 1}).to_list(None)
        # Filter by date if set (handle both entry_date and expense_date fields, and missing dates)
        if df or dt:
            filtered = []
            for e in roz_expenses:
                d = e.get("entry_date") or e.get("expense_date") or ""
                if not d:
                    filtered.append(e)  # Include entries with no date (legacy)
                elif (not df or d >= df) and (not dt or d <= dt):
                    filtered.append(e)
            roz_expenses = filtered
        roz_total = sum(e.get("amount", 0) for e in roz_expenses)
        roz_by_site = defaultdict(float)
        for e in roz_expenses:
            roz_by_site[site_map.get(e.get("site_id", ""), "?")] += e.get("amount", 0)
        results["wallet_expense"] = {
            "label": "Wallet / Roznamcha Expense", "source": "Roznamcha Module",
            "total": round(roz_total, 2), "count": len(roz_expenses),
            "by_site": [{"site": k, "amount": round(v, 2)} for k, v in sorted(roz_by_site.items(), key=lambda x: x[1], reverse=True)],
        }

    # 5. P2 COMMISSION
    if not type_filter or "p2_commission" in type_filter:
        from p2_reporting import commission_postings
        deals = await commission_postings(user, df, dt, s_ids or None)
        p2_total = sum(d["commission_amount"] for d in deals)
        p2_by_site = defaultdict(float)
        for d in deals:
            p2_by_site[site_map.get(d["site_id"], "?")] += d["commission_amount"]
        results["p2_commission"] = {
            "label": "P2 Commission", "source": "P2 Module",
            "total": round(p2_total, 2), "count": len(deals),
            "by_site": [{"site": k, "amount": round(v, 2)} for k, v in sorted(p2_by_site.items(), key=lambda x: x[1], reverse=True)],
        }

    # 6. BG CHARGES (site-tagged — from FD/BG module)
    if not type_filter or "bg_charges" in type_filter:
        bg_q = {"company_id": cid, "expense_date": {"$gte": df, "$lte": dt}}
        if s_ids:
            bg_q["site_id"] = {"$in": s_ids}
        bg_expense_docs = await db.bg_expenses.find(
            counting(bg_q), {"_id": 0, "amount": 1, "site_id": 1}
        ).to_list(None)
        bg_total = sum(e.get("amount", 0) for e in bg_expense_docs)
        bg_by_site_data = defaultdict(float)
        for e in bg_expense_docs:
            bg_by_site_data[site_map.get(e.get("site_id",""), "?")] += e.get("amount",0)
        results["bg_charges"] = {
            "label": "BG Charges", "source": "FD/BG Module (site-tagged)",
            "total": round(bg_total, 2), "count": len(bg_expense_docs),
            "by_site": [{"site": k, "amount": round(v,2)} for k,v in
                        sorted(bg_by_site_data.items(), key=lambda x: x[1], reverse=True)],
        }

    # GRAND TOTAL
    grand_total = sum(r["total"] for r in results.values())
    expense_types_list = [{"type": k, "label": v["label"], "total": v["total"], "count": v["count"]} for k, v in results.items()]
    expense_types_list.sort(key=lambda x: x["total"], reverse=True)

    # ALL SITE TOTALS
    all_site_totals = defaultdict(float)
    for r in results.values():
        for s in r.get("by_site", []):
            all_site_totals[s["site"]] += s["amount"]
    site_summary = [{"site": k, "total": round(v, 2)} for k, v in sorted(all_site_totals.items(), key=lambda x: x[1], reverse=True)]

    return {
        "report_name": "Other Expenses Summary",
        "period": {"from": df, "to": dt},
        "filters": {"sites": [site_map.get(s, s) for s in filter_sids], "expense_types": type_filter or "all"},
        "tiles": {
            "grand_total": round(grand_total, 2),
            "expense_categories": len(results),
            "top_category": expense_types_list[0]["label"] if expense_types_list else "N/A",
            "top_category_amount": expense_types_list[0]["total"] if expense_types_list else 0,
        },
        "by_type": expense_types_list,
        "by_site": site_summary,
        "details": results,
    }
