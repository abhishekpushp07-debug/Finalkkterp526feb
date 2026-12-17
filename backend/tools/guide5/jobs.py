"""Guide 5.4 front page "Background kaam, Excel / PDF, khaali catalog": the background Check everything and Excel / PDF (owner_app/jobs.py),
Excel / PDF on the Naye 25 and every दिखाओ form, a report that asks for one of two picks first (`either`), a catalog with no report (`empty`)
and the Company Insights cards that now tie to their own reports, made from the code the pipeline runs."""
import html
import json
import sys

sys.path.insert(0, "/app/backend")
from owner_app import first50, job_slot, jobs  # noqa: E402

JOB = {"id": "8c1f…", "kind": "check", "status": "running", "done": 41, "total": 109, "error": None, "result": None, "file": None,
       "started_at": "2026-12-17T05:10:02+00:00", "finished_at": None, "seen_at": "2026-12-17T05:10:31+00:00"}
STEPS = [("POST /jobs/check", "Check everything shuru (5.5: sab 105 + unke दिखाओ roop, jo is vyakti ke haq me hain)"),
         ("POST /jobs/files/{report}/{excel|pdf}?filters", "Ek report ki Excel / PDF shuru (wahi filters jo screen par). Doosri Excel / PDF abhi ban rahi ho to 409: uske baad"),
         ("GET /jobs/{id}", "Haal: status queued / running / done / failed, done / total, error; check ka poora jawab `result` me"),
         ("GET /jobs/{id}/file", "Bani hui file (bytes) — share box se bhejo, phone par mat rakho. 5.4.2: 403 = banne ke baad haq / site kam hue, wajah dikhao, nayi file banao"),
         ("GET /jobs/latest/{check|excel|pdf}", "5.4.1: aakhri kaam (app dobara khule to); wahi kaam dobara shuru = wahi job")]


def page() -> str:
    rows = "".join(f"<tr><td><code>{html.escape(a)}</code></td><td>{html.escape(w)}</td></tr>" for a, w in STEPS)
    return f"""<section class="page"><div class="band"><span>Front pages</span><span>Background · Excel / PDF · 5.4</span></div>
<h1>Background kaam, sabki Excel / PDF, saaf jawab</h1>
<h2>1. Check everything aur Export background me</h2>
<table><tr><th>Raasta (/api/owner-app/v1)</th><th>Kya</th></tr>{rows}</table>
<ul><li>Shuru karte hi phone aage badh sakta hai; har 3 second par <code>GET /jobs/{{id}}</code>. Ek vyakti ka ek kind (check / excel / pdf) ek hi kaam:
naya shuru karne par purana hat jaata hai (404 = dobara shuru karo).</li>
<li>Server par ek saath {jobs.GATE._value} kaam; baaki <code>queued</code>. {int(job_slot.STALE.total_seconds() // 60)} minute tak koi khabar nahi = <code>failed</code> ("Server beech me ruk gaya").</li>
<li>Background Check everything me ab Naye 25 bhi ({len(first50.PHONE)} reports + unke roop). Purana <code>GET /check</code> waisa hi (pehle 50).</li></ul>
<pre>{html.escape(json.dumps({"job": JOB}, ensure_ascii=False, indent=1))}</pre>
<h2>2. Excel / PDF</h2>
<ul><li>Naye 25 aur har दिखाओ roop ke catalog me ab <code>files: ["excel", "pdf"]</code>. Haq: website ka Reports export (Owner / Super Admin hamesha).</li>
<li>Har table ki har line (saare panne, 10,000 tak), tiles aur footer; PDF me Hindi naam sahi jude hue (5.4.2). Chhoti report seedha <code>GET /reports/{{id}}/files/{{fmt}}</code>; badi ke liye background.</li></ul>
<h2>3. Saaf jawab</h2>
<ul><li>Report par <code>either</code> (jaise Party Transactions: <code>["party_types", "parties"]</code>): in me se ek chune bina report na kholo, pehle chunne ko kaho.</li>
<li>Catalog me <code>empty</code>: jab is vyakti ke role me ek bhi report nahi (jaise sirf challan wala Site Supervisor) — <code>empty.text</code> aur <code>empty.fix</code> dikhao.</li>
<li>Company Insights: "Active Loans" card = Loan report ka tile "Total Principal"; "Total Supplier Bills" card = Supplier report ke "Bill Value ka hissa" me
Bills + Bina-bill challan; "Cumulative real kharcha" ki site-wise list me "Company level" line, taaki jod card ke barabar ho.</li></ul>
<h2>4. Account (Play Store)</h2>
<ul><li><code>GET /version</code> me <code>company: {{name, code, closes_at}}</code>. <code>POST /sign-out</code> = is vyakti ke saare session band (website + har phone).</li>
<li><code>POST /account/close {{pin, reason}}</code>: staff = maang, Owner ki manzoori (<code>/account/close/requests/{{id}}/approve</code>) ke baad band; Owner = 30 din baad poori company band.
<code>/account/close/cancel</code> = wapas. Kuch mitaya nahi jaata. Website: Settings → Account; bina sign-in: <code>/delete-account</code>.</li></ul></section>"""


def md() -> list[str]:
    return ["", "## Background kaam, Excel / PDF, saaf jawab (5.4)",
            "- `POST /jobs/check`, `POST /jobs/files/{report}/{fmt}`, `GET /jobs/{id}`, `GET /jobs/{id}/file` (har 3 second haal).",
            "- Naye 25 + har दिखाओ roop: `files`. Report `either` = do me se ek pick pehle. Catalog `empty` = koi report nahi, kyun.",
            "- Company Insights ke 3 card ab apni report se milte hain. Account: `/sign-out`, `/account/close` (staff: Owner manzoori; Owner: 30 din), `/version` me `company`.",
            "- Poora: `17-CHANGES-5.4.md`."]
