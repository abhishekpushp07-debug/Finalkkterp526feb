# Phase 63 — Create foundation + first 3 entry forms

Goal: from the "+" bubble a permitted person fills an entry form drawn entirely from the website (`GET /create/{type}`), runs Jaanch, sees the website's own figures/errors, and Saves exactly one entry that lands Unchecked in website Checking. First forms: Daily Kharch, Payment, Individual Bill.

Version: phase-63. Contract: guide 5.6.0 `01-PIPELINE.md` §11, `05-APP-RULES.md` §8, `07-CREATE.md`. Context: `../overview.md` (F-11, F-32). Website owns every number, rule and list; the app adds nothing.

## Functional requirements
- REQ-900 [event] When the "+" bubble opens, the system shall list the entry types from `GET /create` (name + about) above the existing masters "Naya jodo" rows.
- REQ-901 [unwanted] If `GET /create` returns an empty `types[]`, then the system shall show no entry rows (masters rows unchanged).
- REQ-902 [event] When a type is tapped, the system shall draw its boxes from `GET /create/{type}` `fields[]` in the website's order with the website's labels.
- REQ-903 [always] The system shall render each `kind` (money, number, date, list, option, choice, lines, flag, text) with the matching input.
- REQ-904 [state] While a field's `when` condition is false, the system shall hide that field.
- REQ-905 [always] The system shall omit hidden fields from the `values` it sends.
- REQ-906 [event] When an `option` / `list` box opens, the system shall load items from `options/{name}` (with the depended-on box values such as `party_id`, `site_id` in the query) or `/lists/{list}`.
- REQ-907 [always] The system shall apply `default` values (`"today"` = left empty for server) as the website says.
- REQ-908 [event] When the person taps Jaanch, the system shall POST `/create/{type}/jaanch` and show `preview[]` labels/values exactly as sent.
- REQ-909 [unwanted] If Jaanch returns `errors[]`, then the system shall list the website's words top to bottom and keep Save disabled.
- REQ-910 [state] While Jaanch has not returned `ok: true` for the current values, the system shall keep Save disabled.
- REQ-911 [event] When any box changes after Jaanch, the system shall require Jaanch again.
- REQ-912 [event] When Jaanch returns `warning`, the system shall show `warning.message` and `matches[]` with a "Phir bhi save" choice that sets `confirm_box` true and re-runs Jaanch.
- REQ-913 [state] While Jaanch `mode` is `"checks_only"`, the system shall show the `note` line instead of figures.
- REQ-914 [event] When the form opens, the system shall create one new save key (UUID) used as `Idempotency-Key` for every Save of these values.
- REQ-915 [unwanted] If a Save gets no answer / timeout / network loss, then the system shall retry with the same values and the same key.
- REQ-916 [unwanted] If Save returns `423`, then the system shall wait 2 seconds and retry with the same key.
- REQ-917 [unwanted] If Save returns `ok: false`, then the system shall show the website's `errors[]` / warning text unchanged.
- REQ-918 [event] When Save returns `ok: true`, the system shall show the website `message` and entry `number`, with a button that opens the saved entry.
- REQ-919 [event] When a new form starts after a successful Save, the system shall use a new save key.
- REQ-920 [unwanted] If a create call returns `403`, then the system shall show the website's refusal line; `401`/`451` shall return to Darshan.
- REQ-921 [always] The system shall not compute, round or alter any amount; values are sent as typed (money 2 decimals).
- REQ-922 [always] The system shall fill "pick sets other box" rules only where 07-CREATE.md says so (Bill: bill_type → party_type; Payment: payment_type → party_type; Payment staff slip → type + slip balance from the option item). (interpreted)
- REQ-923 [unwanted] If the person presses Back with filled boxes, then the system shall ask "Form chhod dein?" before leaving. (interpreted)

## Quality requirements
```
Q-900  Tag: Money.Duplicate
       Scale: entries created per form submission (double tap, retry, network drop)
       Meter: live test on ST7301/WA2606, 5 trials incl. forced drop
       Must: exactly 1   Plan: exactly 1
Q-901  Tag: Money.Fidelity
       Scale: preview / saved figures differing from website
       Meter: compare Jaanch preview vs saved entry on website, every form
       Must: 0   Plan: 0
Q-902  Tag: Exposure.Rights
       Scale: types shown that the person lacks website right for
       Meter: Owner vs Checker vs Supervisor GET /create compare
       Must: 0   Plan: 0
Q-903  Tag: Speed.FormOpen
       Scale: ms from tap to first box drawn on 4G
       Meter: browser timing, 5 trials
       Must: 1500   Plan: 600 (estimate)
Q-904  Tag: Usability.FirstEntry
       Scale: minutes for owner to save a Daily Kharch unaided
       Meter: human
       Must: 2   Plan: 1
```
Writes only ST7301 / WA2606; FU1750, JO2026, LO2600 read-only. Each test entry is recorded in PROGRESS.md (number + company) so the owner can see it in website Checking.
