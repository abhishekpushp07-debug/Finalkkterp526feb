# 06 — Findings, "Nahi bani", khud liye gaye faisle

Yeh panna website wale project ne likha hai. Website me kuch "theek" nahi kiya gaya; jo dikha woh yahan likha hai taaki owner tay kare.

## Findings

| # | Kya dikha | Kahan | Pipeline kya karta hai |
|---|---|---|---|
| F1 | "Active Loans" card par click se Loan Aggregate popup khaali khulta hai (loan ki list sirf "Loan Aggregate Report" card ke saath aati hai). | Company Insights | Website jaisa: "Active Loans" se khaali list; "Loan Aggregate Report" se poori list. |
| F2 | Purana "route inventory" check (`tools/route_drift_guard.py`) is kaam se pehle se fail hai: uski suchi mahino purani hai. | Website ka andar ka tool | Chheda nahi gaya. Pipeline ke naye pate access-control ki asli suchi (`route_policies.json`) me darj hain. |

(Phase 2 aur 3 me jo aur milega woh yahan judta jayega.)

## Global list jo website ki report ke filter me nahi hai

(Phase 2 ke ant me poori suchi yahan.)

## "Nahi bani"

(Abhi koi nahi.)

## Khud liye gaye faisle

| # | Faisla | Kyun |
|---|---|---|
| D1 | Pipeline website ke apne address ko server ke andar, usi user ke sign-in se padhta hai. | Ek hi formula, ek hi haq, ek hi number. Pipeline me koi doosra hisaab nahi. |
| D2 | Jahan website ki screen khud jod lagati hai (jaise "Recognised Income", ya popup me chune hue suppliers ka Grand Total), pipeline wahi jod usi kram me lagata hai aur guide me likhta hai. | App ko koi hisaab na lagana pade. |
| D3 | Reports Hub ki catalog reports (Quick Reports, Full Reports, Expense Reports, Inventory Reports) pipeline me nahi hain. | Owner ki report list (plan ka section 5) me nahi hain. Unka zyaadatar data Universal Report ki books me hai. |
| D4 | Guide me test companies ke naam "Test company A / B / C" likhe hain. | Guide me koi code ya phone nahi likhna. |
