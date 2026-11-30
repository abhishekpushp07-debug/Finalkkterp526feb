# 03 — Global lists aur "Global list check"

> Yeh file `backend/tools/owner_app_guide.py` se banti hai. Haath se mat badlo. Pipeline `owner-app/v1` · guide 1.0.0 · 30 Nov 2026.

## Global lists

Pata: `GET /api/owner-app/v1/lists` (suchi) aur `GET /api/owner-app/v1/lists/{key}?search=&limit=50&after=`.

| key | naam | website ka apna address | extra filter |
|---|---|---|---|
| `sites` | Sites | `/api/sites` | — |
| `party-types` | Individual types | `/api/party-types` | — |
| `parties` | Individuals | `/api/parties` | `type` |
| `items` | Items | `/api/items` | `category_id` |
| `item-categories` | Item categories | `/api/masters/item-categories` | — |
| `budget-heads` | Budget heads | `/api/budget/categories` | — |
| `bank-accounts` | Bank accounts | `/api/bank-accounts` | — |
| `cash-wallets` | Cash wallets | `/api/roznamcha/wallets` | — |
| `users` | Staff / users | `/api/access-control/users` | — |
| `modules` | Modules (entry types) | `/api/checking/pending` | — |

Har jawab: `items` (id, name, ...), `total`, `next` (agla panna maangne ke liye `after` me bhejo; `null` = list khatm), `limit`, `search`.
Haq website jaise: jis list ka website par haq nahi, uska jawab 403. Site-limited user ko sirf apni sites.

## Global list check (har report × har filter)

| Report | Filter | Kaun si list | Website par poori | Pipeline me poori |
|---|---|---|---|---|
| Current Status | Site Filter | `sites` | haan | haan |
| Total Party Dues | Types | `party-types` | haan | haan |
| Total Party Dues | Sites | `sites` | haan | haan |
| Total Party Dues · one Individual type | Sites | `sites` | haan | haan |
| Total Party Dues · one Individual | Sites | `sites` | haan | haan |
| Company Insights · card popup (27 cards) | Sites | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Supplier Report | Suppliers | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Supplier Report | Sites | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Party (Except Suppliers) | Party Types | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Party (Except Suppliers) | Individuals | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Party (Except Suppliers) | Sites | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Site Report | Suppliers | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Site Report | Sites | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Concurrent Party Report (Site-wise) | Sites | `sites` | haan | haan |
| Universal Report (paanchon books) (abhi baaki) | Sites | `sites` | haan | haan |
| Universal Report (paanchon books) (abhi baaki) | Individual types | `party-types` | haan | haan |
| Universal Report (paanchon books) (abhi baaki) | Individuals | `parties` | haan | haan |
| Universal Report (paanchon books) (abhi baaki) | Item categories | `item-categories` | haan | haan |
| Universal Report (paanchon books) (abhi baaki) | Items | `items` | haan | haan |
| Universal Report (paanchon books) (abhi baaki) | Due / Advance / Settled | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Universal Report (paanchon books) (abhi baaki) | Chapters | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Universal Report (paanchon books) (abhi baaki) | Chapter order | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Universal Report (paanchon books) (abhi baaki) | Site cards | `sites` | haan | haan |
| Dues & Advance Book (abhi baaki) | Individual types | `party-types` | haan | haan |
| Dues & Advance Book (abhi baaki) | Individuals | `parties` | haan | haan |
| Dues & Advance Book (abhi baaki) | Sites | `sites` | haan | haan |
| Bank Book (abhi baaki) | Bank account | `bank-accounts` | haan | haan |
| Cash Day Book (abhi baaki) | Sites | `sites` | haan | haan |
| Loan & Interest (abhi baaki) | Loan | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Site Cost (abhi baaki) | Site | `sites` | haan | haan |
| Audit (CA) book (abhi baaki) | Sites | `sites` | haan | haan |
| Individual ledger (har type) (abhi baaki) | Individual | `parties` | haan | haan |
| Individual ledger (har type) (abhi baaki) | Sites | `sites` | haan | haan |
| Lender Statements (monthly) (abhi baaki) | Month | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| P2 reports (5) (abhi baaki) | P2 parties | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| PC reports (4) (abhi baaki) | Sites | `sites` | haan | haan |
| PC reports (4) (abhi baaki) | Govt officer | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| TDS Register (abhi baaki) | Sites | `sites` | haan | haan |
| Salary TDS — Govt ko dena baaki (abhi baaki) | Month | report ki apni list | nahi — sirf is report me aaye naam | website jaisa (wahi naam) |
| Tax Summary (GST + TDS) (abhi baaki) | Sites | `sites` | haan | haan |
| Employee tracking (abhi baaki) | Staff / user | `users` | haan | haan |
| Global history (abhi baaki) | Module | `modules` | haan | haan |
| Global history (abhi baaki) | User | `users` | haan | haan |
| Checking dashboard (sirf dekhna) (abhi baaki) | Module | `modules` | haan | haan |

Jahan website ki report me koi zaroori global list filter me nahi hai, woh `06-FINDINGS.md` me likha hai. Pipeline use chupchaap nahi jodta.

