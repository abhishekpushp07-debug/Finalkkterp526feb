"""Guide 5.4.2 front page "Sample answers" (R-BUG-510): one real answer of each of the Naye 25 reports, from the test company,
read from docs/owner-app/samples/naye/<report>.json (tools/naye_samples.py), so the book shows what the phone really gets."""
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, "/app/backend")
from owner_app import first50, registry  # noqa: E402

SAMPLES = Path("/app/docs/owner-app/samples/naye")


def short(value: object, most: int = 230) -> str:
    text = json.dumps(value, ensure_ascii=False, default=str)
    return html.escape(text if len(text) <= most else text[:most] + " …")


def block_rows(sample: dict) -> str:
    out = []
    for b in [*(sample.get("blocks") or []), *(x for e in sample.get("entities") or [] for x in e.get("blocks") or [])]:
        if b.get("type") == "tiles":
            out.append(f"<tr><td>tiles</td><td>{short([[t.get('label'), t.get('value')] for t in b.get('items') or []][:6])}</td></tr>")
        elif b.get("type") == "table":
            page = f"<br>page {short(b['page'])}" if b.get("page") else ""
            cut = f"<br><i>{html.escape(b['_sample'])}</i>" if b.get("_sample") else ""
            first = short(b["rows"][0]) if b.get("rows") else "(koi line nahi)"
            out.append(f"<tr><td>table · {html.escape(b.get('title') or '')}</td><td>columns {short([c['key'] for c in b.get('columns') or []])}"
                       f"<br>pehli line {first}{page}{cut}</td></tr>")
        elif b.get("type") == "note" and b.get("text"):
            out.append(f"<tr><td>note</td><td>{html.escape(b['text'][:200])}</td></tr>")
    return "".join(out[:8])


def one(n: int, rid: str) -> str:
    sample = json.loads((SAMPLES / f"{rid}.json").read_text())
    ask = "?limit=3" if sample.get("request", {}).get("limit") else ""
    sent = ", ".join(f"{w.get('label')}: {w.get('text')}" for w in (sample.get("applied") or {}).get("filters") or [] if isinstance(w, dict)) or "—"
    return (f"<h3>{n}. {html.escape(registry.REPORTS[rid]['name'])} <code>{rid}</code></h3><p><code>GET /reports/{rid}{ask}</code> · {sample.get('status')}"
            f" · filters: {html.escape(sent)} · entities {len(sample.get('entities') or [])}</p><table>{block_rows(sample)}</table>")


def page() -> str:
    body = "".join(one(n, rid) for n, rid in enumerate(first50.NEW_25, 51))
    return f"""<section class="page"><div class="band"><span>Front pages</span><span>Sample answers · 5.4.2</span></div>
<h1>Sample answers: Naye 25 reports</h1>
<ul><li>Har report ka ek asli jawab (test company ST7301, Owner). Poora JSON: <code>samples/naye/&lt;report&gt;.json</code>.</li>
<li>Pages wali table <code>limit=3</code> se maangi gayi: <code>page.total</code> asli ginti, <code>page.more</code> = aage aur lines. Baaki table me 3 se zyada lines hon to
<code>_sample</code> batata hai kitni thi. Phone / account number chhupaye gaye.</li></ul>{body}</section>"""


def md() -> list[str]:
    return ["", "## Sample answers (5.4.2)", "- Naye 25 reports ka ek-ek asli jawab: `samples/naye/<report>.json` (pages wali table `limit=3`, `page` sahi)."]
