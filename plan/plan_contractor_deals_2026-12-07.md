# Contractor Deals — 100% flexible (owner 2026-12-07) · PREVIEW only, pockets in order, owner said "do all, decide yourself"

Owner answers (final): many deals on the same work · payment picks the deal (Payment form + wallet), ledger system (never bill-wise) ·
deal = stages, each its own pay mix (fixed / sq ft / attendance / any mix, e.g. half roof sq ft + half roof attendance) ·
stages by hand OR from Work Programme, WP progress shown, billing manual · entry without a deal -> automatic default deal priced from
the rate list, and a "Fix deals" place listing such deals · remove Old Deals tab AND cancel their bills (testing only) ·
LR tiles (Kul kaam / Bill baaki / Bill bana) clickable lists with global filter + Create bill · Subcontract = big main button.

Model: sc_deals (deal: site + contractor + name, kind deal|auto) -> subcontracts docs = STAGES (deal_id + one Site Work, any pay mix).
Stage typed by hand = a new Site Work; from WP = WP stage copied into Site Works (existing sync). live_key = deal_id:work_id.
Bill = one deal (new bills); legacy multi-theka bills split by share. Per-deal ledger = party ledger rows partitioned
(bills by deal share, payments by sc_deal_id, rest = Common); combined ledger unchanged.

| Pocket | What | Status |
|---|---|---|
| C1 | Register-se-bill of subcontract entries shows on the card (+ old bills linked once, metadata only) | DONE preview (3 tests) |
| C2a | Deal layer backend: sc_deals, stages, migration (existing thekas -> "Deal 1" per site+contractor), many deals same work | DONE preview (6 tests) |
| C2b | Subcontract tab deal-wise UI (work-wise view kept as toggle), Naya deal, Stage jodo, deal bill | DONE preview |
| C3 | Stage by hand (new Site Work) / from Work Programme + WP progress on stage | DONE preview (3 tests) |
| C4 | Entry form Deal -> Stage; auto default deal (rate list) + "Fix deals" place (rename / move entries) | DONE preview (5 tests) |
| C5 | Payment form + wallet: optional Deal; per-deal ledger + Common; statement | DONE preview (5 tests) |
| C6 | LR tiles clickable lists + global filter + Create bill (per deal) | DONE preview (UI) |
| C7 | Subcontract big main button; Old Deals tab removed + owner clean-up (cancel old-deal bills, remove old deals) | DONE preview (2 tests; ST7301 retired) |

Live note: old deals in production are retired only when the Owner presses "Purane deal hatao" (Subcontract tab) after publish.
