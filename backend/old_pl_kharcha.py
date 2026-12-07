"""Kharcha Pocket 6 (owner 2026-12-07, Milaan): the older P&L screens (Site-wise P&L, Site Performance) take their kharcha from
the live Current Status card, so every screen shows one number. Revenue, FD principal loss and the profit formulas stay as they were;
internal site transfers stay outside these screens, as before."""
from feature_flags import flag_enabled

PIECES = ("supplier_bills", "non_supplier_payments", "daily_kharch", "salary", "roznamcha", "p2_commission", "bg_charges",
          "govt_expense", "pc", "interest")


def old_pl_rule(company_id=None):
    return flag_enabled("KHARCHA_OLD_PL_MILAAN_V27", company_id=company_id)


def _pieces(row):
    cc = row["cost_components"]
    return {"supplier_bills": row["total_bill_value"], "non_supplier_payments": row["non_supplier_cost"],
            "daily_kharch": cc["daily_kharch"], "salary": cc["salary"], "roznamcha": cc["wallet"], "p2_commission": cc["p2_commission"],
            "bg_charges": cc["bg_charges"], "govt_expense": cc["govt_deductions"], "pc": row["pc_cost"], "interest": cc["interest_paid"]}


async def card_kharcha(company_id, date_from, date_to, site_ids=None):
    """({site_id: kharcha pieces}, company pieces) from the card for the same period and sites (no dates = all recorded history)."""
    from routers.dashboard_widgets import compute_partb_site_table
    rows, totals, _ = await compute_partb_site_table(company_id, date_from or "2000-01-01", date_to or "2099-12-31", list(site_ids) if site_ids else None)
    by_site = {r["site_id"]: _pieces(r) for r in rows}
    company = {k: round(sum(p[k] for p in by_site.values()), 2) for k in PIECES}
    return by_site, company


def with_card_kharcha(values, pieces):
    """The old P&L figures for one site / the company, kharcha replaced by the card's pieces; same formulas after that."""
    v = {**values, **{k: round(pieces.get(k, 0), 2) for k in PIECES}}
    overhead = round(v["daily_kharch"] + v["salary"] + v["roznamcha"] + v["p2_commission"] + v["bg_charges"] + v["govt_expense"]
                     + v["fd_principal_loss"] + v["pc"], 2)
    other_expense = round(overhead + v["interest"], 2)
    total_expense = round(v["supplier_bills"] + v["non_supplier_payments"] + other_expense, 2)
    gross_profit = round(v["recognized_revenue"] - v["supplier_bills"] - v["non_supplier_payments"] - overhead, 2)
    net_profit = round(v["total_revenue"] - total_expense, 2)
    return {**v, "interest_accrued": v["interest"], "overhead": overhead, "other_expense": other_expense, "total_expense": total_expense,
            "direct_cost": v["supplier_bills"], "gross_profit": gross_profit, "net_profit": net_profit,
            "gross_margin_pct": round(gross_profit * 100 / v["revenue"], 1) if v["revenue"] else 0,
            "net_margin_pct": round(net_profit * 100 / v["total_revenue"], 1) if v["total_revenue"] else 0}


BASIS = ("Per site: revenue = recognised client revenue + other income; cost = the Current Status card's kharcha (supplier bill value, "
         "payments to others, salary paid + TDS jama, byaaj diya, other cost) + FD principal loss; profit = revenue − cost. Internal transfers excluded.")
PERF_NOTE = ("Revenue = recognised client revenue (gross receipts − retention held). Total revenue = revenue + other income. "
             "Total expense = the Current Status card's kharcha (supplier bill value + payments to others + daily kharch + salary paid + "
             "Salary TDS jama + wallet + P2 commission + BG charges + govt receipt deductions + PC + byaaj diya) + FD principal loss. "
             "Gross profit = revenue − total expense before byaaj; net profit = total revenue − total expense. Internal site transfers excluded. "
             "Challans are not cost.")
