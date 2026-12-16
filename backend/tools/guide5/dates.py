"""Guide 5.3 front page "Tareekh, Wallet naam, Checking tag": the entry-day box of the Create forms (allowed days + one-tap chips), the
Wallet ledger's name over its narration and Checking's "N din baad likhi", made from the code the pipeline runs (entry_days, late_entry)."""
import html
import json
import sys

sys.path.insert(0, "/app/backend")
from entry_days import CHIPS  # noqa: E402
from entry_window import DAYS, ENTRY_DATES  # noqa: E402
from owner_app import create  # noqa: E402

DAYS_SAMPLE = {"today": "2026-12-16", "earliest": "2026-12-13", "days": 3, "unlimited": False,
               "chips": [{"label": "Aaj", "day": "2026-12-16"}, {"label": "Kal", "day": "2026-12-15"}, {"label": "Parson", "day": "2026-12-14"},
                         {"label": "3 din pehle", "day": "2026-12-13"}],
               "hint": "Yeh entry {n} din purani tareekh par jayegi",
               "outside": "Sirf aaj aur pichhle 3 din (13–16 Dec) ki entry ho sakti hai. Isse purani entry Owner kar sakte hain."}
LATE_SAMPLE = {"days": 2, "text": "2 din baad likhi", "written_at": "2026-12-16T05:12:40+00:00"}


def boxes() -> list[tuple[str, str]]:
    return [(k, f) for k, form in create.TYPES.items() for f in ENTRY_DATES.get(("POST", form["path"]), ()) if f in {x["key"] for x in form["fields"]}]


def page() -> str:
    rows = "".join(f"<tr><td><code>{k}</code></td><td>{html.escape(create.TYPES[k]['name'])}</td><td><code>{f}</code></td></tr>" for k, f in boxes())
    chips = " · ".join(label for label, _ in CHIPS)
    return f"""<section class="page"><div class="band"><span>Front pages</span><span>Tareekh · Wallet · Checking · 5.3</span></div>
<h1>Tareekh ki khidki, Wallet me naam, Checking me "baad me likhi"</h1>
<h2>1. Create form: entry ka din</h2>
<ul><li>Owner ka niyam: entry me sirf <b>aaj aur pichhle {DAYS} din</b> (India time, raat 12 baje din badalta hai). Owner aur Super Admin: koi bhi din.</li>
<li>Form ke entry-din wale box me ab <code>days</code> aata hai. Calendar me <code>earliest</code> se pehle ke din band (grey); <code>earliest</code> null = koi bhi purana din.</li>
<li>Box ke neeche gol buttons: <b>{chips}</b> (<code>days.chips</code>, ek tap = woh din). Daba hua button ubhra hua.</li>
<li>Purana din chuna ho to halki line <code>days.hint</code> ({{n}} = kitne din purana). Khidki se bahar: <code>days.outside</code> shaant rang me, laal nahi.</li>
<li>Server hamesha khud jaanchta hai: Jaanch aur Save dono wahi line <code>errors[0]</code> me dete hain. Aage ki tareekh ka niyam pehle jaisa.</li></ul>
<pre>{html.escape(json.dumps(DAYS_SAMPLE, ensure_ascii=False, indent=1))}</pre>
<table><tr><th>Form</th><th>Naam</th><th>Entry-din box</th></tr>{rows}</table>
<h2>2. Wallet ledger: naam upar, narration neeche</h2>
<ul><li>Report <code>wallet-ledger</code> ki table me column <code>name</code> ("Kisko / kisse") par <code>"above": "narration"</code>: ek hi khaane me naam mota,
uske theek neeche narration chhote halke akshar me. Narration column alag mat dikhao.</li>
<li>Sirf ek likha ho to wahi upar. Naam aur narration ek jaise (chhote-bade akshar chhod kar) to ek hi baar.</li></ul>
<h2>3. Checking: "baad me likhi"</h2>
<ul><li>Checking card (<code>GET /checking</code>) me <code>late</code>: entry apne din ke baad wale din likhi gayi to chhota tag <code>late.text</code>,
saath me <code>late.written_at</code> (India time me dikhao, jaise "16 Dec, 10:42 am"). Entry kholne par wahi tag card se.</li>
<li>Check / Flag / Reject pehle jaise. Salary slip, opening, FD / BG ki shuruaat, rate badlaav aur Drive file par tag nahi.</li></ul>
<pre>{html.escape(json.dumps({"late": LATE_SAMPLE}, ensure_ascii=False, indent=1))}</pre></section>"""


def md() -> list[str]:
    return ["", "## Tareekh, Wallet naam, Checking tag (5.3)",
            f"- Create: entry-din box par `days` (aaj + pichhle {DAYS} din; Owner / Super Admin koi bhi din), chips " + ", ".join(label for label, _ in CHIPS) + ".",
            "- Wallet ledger: `name` column par `above: narration` = ek khaane me naam upar, narration neeche.",
            "- Checking card: `late` = {days, text, written_at} (\"2 din baad likhi\"). Poora: `16-CHANGES-5.3.md`."]
