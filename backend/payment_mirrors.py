"""Payment rows that only mirror cash of a salary, loan or advance source; never an independent cost."""
CASH_MIRROR_MODULES = ["salary", "salary_payout_reversal", "loan", "staff_advance",
                       "staff_advance_refund", "staff_advance_refund_reversal"]
SALARY_MODULES = {"salary", "salary_payout_reversal"}
ADVANCE_MODULES = {"staff_advance", "staff_advance_refund", "staff_advance_refund_reversal"}
