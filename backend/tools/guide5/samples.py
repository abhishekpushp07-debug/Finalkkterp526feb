"""Guide front pages "Sample answers" (R-BUG-510): one real answer of each of the Naye 25 (5.4.2) and the Aur kaam 30 (5.5), from the test
company, read from docs/owner-app/samples/naye|aur/<report>.json (tools/naye_samples.py), so the book shows what the phone really gets."""
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, "/app/backend")
from owner_app import first50, registry

SAMPLES = Path("/app/docs/owner-app/samples/naye")


def short(value: object, most: int = 230) -> str:
    text = json.dumps(value, ensure_ascii=False, default=str)
    return html.escape(text if len(text) <= most else text[:most] + " …")


def pairs(items: list) -> str:
    """Every tile / fact, whole: label = value (the value as the JSON carries it)."""
    return " · ".join(f"{html.escape(str(label))} = {short(value, 10**6)}" for label, value in items)


def total(b: dict) -> str:
    """The table's whole Total line, column by column (R-BUG-598); a cursor-paged table's Total is of that page only."""
    if not b.get("total"):
        return "<br>Total: (is table ka Total nahi aata)"
    cells = pairs([(c["label"], b["total"][c["key"]]) for c in b.get("columns") or [] if b["total"].get(c["key"]) not in (None, "")])
    return f"<br><b>Total</b>{' (sirf is page ke lines ka)' if 'after' in (b.get('page') or {}) else ''}: {cells}"


def block_rows(sample: dict) -> str:
    out = []
    for b in [*(sample.get("blocks") or []), *(x for e in sample.get("entities") or [] for x in e.get("blocks") or [])]:
        if b.get("type") == "tiles":
            cursor = " (sirf is page ke lines ka)" if any("after" in (x.get("page") or {}) for x in sample.get("blocks") or [] if x) else ""
            out.append(f"<tr><td>tiles ({len(b.get('items') or [])}){cursor}</td><td>{pairs((t.get('label'), t.get('value')) for t in b.get('items') or [])}</td></tr>")
        elif b.get("type") == "facts":
            out.append(f"<tr><td>facts</td><td>{pairs(b.get('items') or [])}</td></tr>")
        elif b.get("type") == "table":
            page = f"<br>page {short(b['page'])}" if b.get("page") else ""
            cut = f"<br><i>{html.escape(b['_sample'])}</i>" if b.get("_sample") else ""
            first = "<br>".join(f"line {i} {short(r, 10**6)}" for i, r in enumerate((b.get("rows") or [])[:3], 1)) or "(koi line nahi)"   # R-BUG-510: each sample line whole
            first += f"<br><i>+{len(b['rows']) - 3} aur lines JSON me</i>" if len(b.get("rows") or []) > 3 else ""
            out.append(f"<tr><td>table · {html.escape(b.get('title') or '')}</td><td>columns {short([c['key'] for c in b.get('columns') or []])}"
                       f"<br>{first}{page}{cut}{total(b)}</td></tr>")
        elif b.get("type") == "note" and b.get("text"):
            out.append(f"<tr><td>note</td><td>{html.escape(b['text'][:200])}</td></tr>")
    return "".join(out)


def one(n: int, rid: str, folder: Path) -> str:
    sample = json.loads((folder / f"{rid}.json").read_text())
    ask = "&".join(f"{k}={v}" for k, v in (sample.get("request") or {}).items())
    sent = ", ".join(f"{w.get('label')}: {w.get('text')}" for w in (sample.get("applied") or {}).get("filters") or [] if isinstance(w, dict)) or "—"
    return (f"<h3>{n}. {html.escape(registry.REPORTS[rid]['name'])} <code>{rid}</code></h3><p><code>GET /reports/{rid}{'?' + html.escape(ask) if ask else ''}</code> · {sample.get('status')}"
            f" · filters: {html.escape(sent)} · entities {len(sample.get('entities') or [])}</p><table>{block_rows(sample)}</table>")


INTRO = """<li>Pages wali table <code>limit=3</code> se maangi gayi: <code>page.total</code> asli ginti, <code>page.more</code> = aage aur lines. Baaki table me 3 se zyada lines hon to
<code>_sample</code> batata hai kitni thi. Phone / account number chhupaye gaye.</li>
<li>Har report ke <b>saare tiles</b> aur har table ka <b>poora Total</b> (column ke naam se) yahan hai. Loan interest jaisi cursor (<code>after</code>) wali report me tiles aur Total us page ke hain.</li>"""


def page() -> str:
    """Two front pages: the Naye 25 (5.2) and the Aur kaam 30 (5.5)."""
    naye = "".join(one(n, rid, SAMPLES) for n, rid in enumerate(first50.NEW_25, 51))
    aur = "".join(one(n, rid, SAMPLES.parent / "aur") for n, rid in enumerate(first50.NEW_30, 76))
    return f"""<section class="page"><div class="band"><span>Front pages</span><span>Sample answers · 5.4.2</span></div>
<h1>Sample answers: Naye 25 reports</h1>
<ul><li>Har report ka ek asli jawab (test company ST7301, Owner). Poora JSON: <code>samples/naye/&lt;report&gt;.json</code>.</li>
{INTRO}</ul>{naye}</section>
<section class="page"><div class="band"><span>Front pages</span><span>Sample answers · 5.5</span></div>
<h1>Sample answers: Aur kaam ki reports (30)</h1>
<ul><li>5.5 ki 30 reports ka ek-ek asli jawab (test company ST7301, Owner). Poora JSON: <code>samples/aur/&lt;report&gt;.json</code>. Party Transactions
<code>party_types=supplier</code> ke saath (website pehle Party type ya Party maangti hai: <code>either</code>).</li>
{INTRO}</ul>{aur}</section>"""


def md() -> list[str]:
    return ["", "## Sample answers (5.4.2, 5.5)", ("- Naye 25 reports ka ek-ek asli jawab: `samples/naye/<report>.json`; Aur kaam 30: `samples/aur/<report>.json` "
                                                "(pages wali table `limit=3`, `page` sahi; saare tiles aur har table ka poora Total).")]
