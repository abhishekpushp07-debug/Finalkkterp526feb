"""Work Programme reports as the book shows them: the same tiles, tables and column names as the report screens
(mirror of frontend/src/components/reports/progressReportConfig.js; one entry per report function)."""
from .blocks import col


def money(key, label):
    return col(key, label, "money")


def text(key, label):
    return col(key, label)


def month(key, label):
    return col(key, label, "month")


def count(key, label):
    return col(key, label, "count")


def qty(key, label):
    return col(key, label, "qty")


def pct(key, label):
    return col(key, label, "pct")


SITE = text("site", "Site")
ITEM = [SITE, text("item_name", "Item"), text("unit", "Unit")]
STAGE_ROWS = [SITE, text("stage", "Stage"), month("month", "As-of month"), pct("planned_month", "Planned (month)"), pct("achieved_month", "Achieved (month)"),
              pct("planned_cum", "Planned (cum.)"), pct("achieved_cum", "Achieved (cum.)"), pct("gap", "Gap (pts)"), pct("remaining", "Left to do"), text("status", "Status")]
SITE_ROWS = [SITE, text("project", "Project"), count("stages", "Stages"), count("behind", "Behind"), pct("planned_cum", "Planned %"), pct("achieved_cum", "Work done % (WP)"),
             pct("gap", "Gap (pts)"), money("work_order", "Work order"), money("billed", "Govt billed (gross)"), pct("billing_pct", "Billed %"),
             pct("physical_vs_billing", "Work done − billed (pts)"), text("status", "Status")]
MONTH_ROWS = [SITE, text("stage", "Stage"), month("month", "Month"), pct("planned", "Planned"), pct("achieved", "Achieved"), pct("planned_cum", "Planned (cum.)"),
              pct("achieved_cum", "Achieved (cum.)"), pct("gap", "Gap (pts)")]
SLIP_ROWS = [SITE, text("stage", "Stage"), pct("planned_cum", "Planned (cum.)"), pct("achieved_cum", "Achieved (cum.)"), pct("gap", "Slip (pts)"), pct("remaining", "Left to do"),
             pct("next_target", "Next month target"), month("last_month", "Plan ends"), count("months_left", "Months left"), pct("needed_per_month", "Needed / month"),
             text("slip_level", "Level"), text("plan_note", "Note")]
TWO_EXEC = [qty("wp_qty", "WP executed"), qty("stock_qty", "Stock used"), qty("wp_vs_stock_qty", "WP − stock")]
EXEC = [qty("target_qty", "Target qty"), qty("wp_qty", "Executed qty (WP)"), qty("var_qty", "Executed − target (qty)"), qty("stock_qty", "Stock used qty"),
        qty("wp_vs_stock_qty", "WP − stock (qty)"), money("target_amt", "Target value"), money("wp_amt", "Executed value (WP)"),
        money("var_amt", "Executed − target (value)"), money("stock_amt", "Stock used value"), money("wp_vs_stock_amt", "WP − stock (value)"),
        money("qty_effect", "Qty effect"), money("price_effect", "Price effect")]
STAGE_ITEM_ROWS = [SITE, text("stage", "Stage"), text("item_name", "Item"), text("unit", "Unit"), *EXEC, text("qty_status", "Qty"), text("amt_status", "Value")]
ITEM_ROWS = [*ITEM, count("stages", "Stages"), *EXEC, text("qty_status", "Qty"), text("amt_status", "Value")]
TREND_ROWS = [SITE, month("month", "Month"), money("target_value", "Target"), money("actual_value", "Actual use"), money("variance", "Variance"),
              money("cum_target", "Target (cum.)"), money("cum_actual", "Actual (cum.)"), money("cum_variance", "Variance (cum.)"), text("status", "Status"), text("coverage", "Coverage")]

PROGRESS_TILES = [("achieved_cum", "Work done % (WP)", "pct"), ("planned_cum", "Planned %", "pct"), ("gap", "Gap (pts)", "pct"), ("billed_to_date", "Govt billed to date", "money"),
                  ("stage_count", "Stages", "count"), ("behind_count", "Behind", "count"), ("ahead_count", "Ahead", "count"), ("complete_count", "Complete", "count"),
                  ("site_count", "Sites", "count"), ("missing_programme_count", "No programme date", "count")]
MATERIAL_TILES = [("wp_executed_value", "WP executed value", "money"), ("target_value", "Target value", "money"), ("variance_value", "Executed − target (value)", "money"),
                  ("stock_used_value", "Stock used value", "money"), ("wp_vs_stock_value", "WP − stock (value)", "money"), ("differing_rows", "Rows where WP ≠ stock", "count"),
                  ("unplanned_rows", "Unplanned rows", "count"), ("row_count", "Rows", "count"), ("item_count", "Items", "count"), ("stage_count", "Stages", "count")]
TREND_TILES = [("actual_value", "Actual use (value)", "money"), ("target_value", "Target (value)", "money"), ("variance_value", "Variance", "money"), ("var_value", "Variance", "money"),
               ("month_count", "Months", "count"), ("no_use_months", "Months with no use", "count")]
STOCK_TILES = [("item_count", "Items", "count"), ("short_count", "Short now", "count"), ("differing_rows", "Rows where WP ≠ stock", "count"), ("short_30_count", "Short in 30 days", "count"),
               ("short_90_count", "Short in 90 days", "count"), ("blocked_value", "Blocked in excess stock", "money"), ("excess_count", "Items in excess", "count"),
               ("high_risk_stages", "High-risk stages", "count"), ("medium_risk_stages", "Medium-risk stages", "count"), ("short_item_count", "Items jointly short", "count")]

# (report function, code, tiles, [(section key, table title, columns)])
REPORTS = [
    ("stock_vs_planned", "S1", STOCK_TILES, [("items", "Item: remaining need vs usable stock (minus gap = short)", [
        *ITEM, qty("planned_qty", "Planned"), qty("target_qty", "Target"), *TWO_EXEC, qty("remaining_qty", "Remaining need"), qty("on_hand", "On hand now"),
        qty("gap_qty", "Gap (on hand − remaining)"), qty("baseline_gap_qty", "On hand − full target"), text("status", "Status")])]),
    ("upcoming_need", "S2", STOCK_TILES, [("items", "Planned need in the next 30 / 60 / 90 days vs stock on hand", [
        *ITEM, qty("need_30", "Need 30 d"), qty("need_60", "Need 60 d"), qty("need_90", "Need 90 d"), qty("on_hand", "On hand now"), qty("short_30", "Short 30 d"),
        qty("short_60", "Short 60 d"), qty("short_90", "Short 90 d"), text("status", "Status")])]),
    ("availability_risk", "S3", STOCK_TILES, [
        ("stages", "Stage risk (worst first)", [SITE, text("stage", "Stage"), count("items_needed", "Items needed"), count("items_short", "Items short"),
                                                pct("worst_short_pct", "Worst short %"), text("risk", "Risk")]),
        ("items", "Item: all stages' need vs one shared stock", [*ITEM, qty("joint_need", "Need (all stages)"), qty("on_hand", "On hand (shared)"), qty("joint_short", "Joint short"),
                                                                 pct("short_pct", "Short %"), count("stages_needing", "Stages needing"), text("risk", "Risk")])]),
    ("movement_vs_plan", "S4", TREND_TILES, [
        ("months", "Month totals (value)", [SITE, month("month", "Month"), money("target_value", "Target"), money("actual_value", "Actual use"), money("var_value", "Variance"),
                                            text("status", "Status"), text("coverage", "Coverage")]),
        ("items", "Item by month: target vs actual use", [SITE, month("month", "Month"), text("item_name", "Item"), text("unit", "Unit"), qty("target_qty", "Target qty"),
                                                          qty("actual_qty", "Actual qty"), qty("var_qty", "Qty variance"), money("target_value", "Target value"),
                                                          money("actual_value", "Actual value"), money("var_value", "Value variance"), text("status", "Status")])]),
    ("excess_stock", "S5", STOCK_TILES, [("items", "Stock beyond the unfinished plan", [
        *ITEM, qty("on_hand", "On hand"), qty("future_need", "Unfinished need"), qty("excess_qty", "Excess"), money("rate", "Rate"), money("blocked_value", "Blocked value"),
        text("last_used", "Last used"), count("days_idle", "Days idle"), text("status", "Status")])]),
    ("planned_vs_achieved", "T1", PROGRESS_TILES, [("sites", "Site overall with govt billing beside it", SITE_ROWS), ("stages", "Stages: this month and cumulative", STAGE_ROWS),
                                                   ("months", "Stage × month (cumulative)", MONTH_ROWS)]),
    ("slippage", "T2", [("slipping_count", "Stages slipping", "count"), ("critical_count", "Critical (> 20 pts)", "count"), ("worst_slip", "Worst slip (pts)", "pct"), *PROGRESS_TILES],
     [("slipping", "Stages behind plan (worst first)", SLIP_ROWS)]),
    ("target_vs_executed", "M1", MATERIAL_TILES, [("items", "Item totals across stages", ITEM_ROWS), ("stage_items", "Stage × item: target vs executed vs stock used", STAGE_ITEM_ROWS)]),
    ("material_by_stage", "M2", MATERIAL_TILES, [("pivot", "Material by stage: WP executed qty per stage", None)]),
    ("monthly_trend", "M3", TREND_TILES, [("months", "Month by month (site total)", TREND_ROWS)]),
]


def pivot_columns(data):
    return [*ITEM, *(qty(c["key"], c["label"]) for c in data["sections"].get("stage_columns") or []), qty("wp_qty", "WP executed (all)"), qty("stock_qty", "Stock used"),
            qty("wp_vs_stock_qty", "WP − stock"), money("wp_amt", "WP value"), money("stock_amt", "Stock value")]
