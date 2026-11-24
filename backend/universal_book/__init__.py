"""Universal Report: one book of the whole business (Owner / Super Admin only).

Rules of this package:
1. It never calculates money on its own. Every figure is read from the engine the matching screen already uses.
2. It only reads business data. Its own writes are saved views and book jobs.
3. Screen, PDF and Excel are drawn from the same blocks, so the three always show the same numbers.
"""
