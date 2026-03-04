"""
Canonical Payables Package — B2-B SSOT
Single source of truth for payable totals.
Calls oracle.py helpers; never re-implements sums.
"""
from .payables_v1 import compute_payables_core_v1, run_parity_check_v1

__all__ = ["compute_payables_core_v1", "run_parity_check_v1"]
