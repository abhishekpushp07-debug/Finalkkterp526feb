"""Guide 5.2 front page "Phone ki reports": the first 50, the Naye 25 (Important = the app's 2nd story) and their "दिखाओ" forms, made from
backend/owner_app/first50.py (the same list the catalog sends), so the book can never say another list than the phone gets."""
import html
import sys
from collections.abc import Callable

sys.path.insert(0, "/app/backend")
from owner_app import first50, naye, registry  # noqa: E402


def rows(ids: tuple, where: Callable[[str], str]) -> str:
    out = []
    for n, rid in ids:
        forms = ", ".join(registry.REPORTS[v]["name"] for v in first50.DIKHAO.get(rid, ())) or "—"
        out.append(f"<tr><td>{n}</td><td><b>{html.escape(registry.REPORTS[rid]['name'])}</b></td><td><code>{rid}</code></td>"
                   f"<td>{html.escape(where(rid))}</td><td>{html.escape(forms)}</td></tr>")
    return "".join(out)


def page() -> str:
    head = "<tr><th>#</th><th>Report</th><th>id</th><th>Kahan</th><th>दिखाओ (doosre roop)</th></tr>"
    group = {rid: name for _, name, ids in first50.NAYE for rid in ids}
    fifty = rows(tuple(enumerate(first50.FIRST_50, 1)), lambda rid: "Home" if rid in first50.HOME_28 else "Aur reports")
    new = rows(tuple(enumerate(first50.NEW_25, 51)), lambda rid: f"Naye reports · {group[rid]}")
    return f"""<section class="page"><div class="band"><span>Front pages</span><span>Phone ki reports · 5.2</span></div>
<h1>Phone ki reports: pehli 50 + Naye 25</h1>
<ul><li>Phone ko 75 reports jaati hain (<code>GET /catalog</code> ka <code>groups</code>), har ek ke levels aur "दिखाओ" ke doosre roop ke saath.</li>
<li>Home ka naya khaana <b>"Naye reports"</b> (<code>naye</code>): upar <b>Important</b> (8), phir 6 group. Important app ki
<b>{naye.STORY_PLACE}nd story</b> bhi hai (<code>naye.story.place</code>); pehli story jaisi hai waisi rahe.</li>
<li>Check everything abhi pehli 50 aur unke roop jaanchta hai; Naye 25 background check ke baad judengi.</li>
<li>Baaki {len(first50.later(registry.REPORTS))} bani reports "baad me" (<code>REPORTS-50.md</code>); website par sab waise hi.</li></ul>
<h2>Naye reports (25)</h2><table>{head}{new}</table><h2>Pehli 50</h2><table>{head}{fifty}</table></section>"""


def md() -> list[str]:
    return ["", "## Phone ki reports (5.2)", f"- Pehli 50 + Naye 25 = {len(first50.PHONE)}; Naye reports khaana, Important = app ki {naye.STORY_PLACE}nd story. Suchi: `REPORTS-50.md`.",
            *[f"- {name}: " + ", ".join(registry.REPORTS[r]["name"] for r in ids) for _, name, ids in first50.NAYE]]
