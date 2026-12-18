"""Guide 5.2 front page "Phone ki reports": the first 50, the Naye 25 (Important = the app's 2nd story), 5.5's Aur kaam 30 and their "दिखाओ" forms, made from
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
    part = {rid: name for _, name, ids in first50.AUR for rid in ids}
    aur = rows(tuple(enumerate(first50.NEW_30, 76)), lambda rid: f"Aur kaam ki reports · {part[rid]}")
    return f"""<section class="page"><div class="band"><span>Front pages</span><span>Phone ki reports · 5.6</span></div>
<h1>Phone ki reports: pehli 50 + Naye 25 + Aur kaam 30</h1>
<ul><li>Phone ko {len(first50.PHONE)} reports jaati hain (<code>GET /catalog</code> ka <code>groups</code>), har ek ke levels aur "दिखाओ" ke doosre roop ke saath.</li>
<li>Home ka khaana <b>"Naye reports"</b> (<code>naye</code>): upar <b>Important</b> (8), phir 6 group. Important app ki
<b>{naye.STORY_PLACE}nd story</b> bhi hai (<code>naye.story.place</code>); pehli story jaisi hai waisi rahe.</li>
<li><b>5.5:</b> usi <code>naye.groups</code> me aage 6 group aur, har group par <code>box: "Aur kaam ki reports"</code> (30 reports). Jo app
<code>groups</code> dikhata hai woh inhe bina badlav dikhata hai; chahe to <code>box</code> badalne par naya sirlekh "Aur kaam ki reports" dikhaye.</li>
<li>Background Check everything sab {len(first50.PHONE)} aur unke roop jaanchta hai. Pehli 75 aur Home ki 35 lines bilkul wahi.</li>
<li>Baaki {len(first50.later(registry.REPORTS))} bani reports "baad me" (<code>REPORTS-50.md</code>); website par sab waise hi.</li><li><b>5.6:</b> Full Reports me kai site (<code>?site=a,b</code>); Home ke upar <b>Pinned</b> (<code>catalog.pinned</code>, <code>GET/PUT /pins</code>, 8 tak); reverse entry par <code>original</code> (<code>19-CHANGES-5.6.md</code>).</li></ul>
<h2>Aur kaam ki reports (30, 5.5)</h2><table>{head}{aur}</table>
<h2>Naye reports (25)</h2><table>{head}{new}</table><h2>Pehli 50</h2><table>{head}{fifty}</table></section>"""


def md() -> list[str]:
    return ["", "## Phone ki reports (5.2, 5.5)", (f"- Pehli 50 + Naye 25 + Aur kaam 30 = {len(first50.PHONE)}; Naye reports khaana, Important = app ki {naye.STORY_PLACE}nd story;"
                                                  " 5.5 ke 30 usi `naye.groups` me `box: \"Aur kaam ki reports\"` ke saath. Suchi: `REPORTS-50.md`. 5.6: kai site, Pinned, reverse `original`."),
            *[f"- {name}: " + ", ".join(registry.REPORTS[r]["name"] for r in ids) for _, name, ids in (*first50.NAYE, *first50.AUR)]]
