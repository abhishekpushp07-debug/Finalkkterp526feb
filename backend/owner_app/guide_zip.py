"""The App Agent guide (docs/owner-app) as one .zip for the Owner, with a START-HERE note on top."""
import io
import re
import zipfile
from pathlib import Path

from fastapi import HTTPException

from . import GUIDE_VERSION, PIPELINE
from .first50 import NEW_30

GUIDE = Path(__file__).resolve().parents[2] / "docs" / "owner-app"
FOLDER, BOOK = f"dharm-app-guide-{GUIDE_VERSION}", GUIDE_VERSION.rsplit(".", 1)[0]   # BOOK: guide-5/DHARM-GUIDE-<BOOK>.pdf

START_HERE = f"""# START HERE — "धर्म" owner app ka guide

Pipeline: `{PIPELINE}` · Guide version: **{GUIDE_VERSION}**

Yeh zip us App Agent ke liye hai jo Android app **"धर्म"** banayega. App reports padhta hai, aur website ke apne save se 13 entry (photo ke saath) aur Checking karta hai.

## 5.6: pehle yeh

0. `guide-5/DHARM-GUIDE-{BOOK}.pdf` — poori tasveer wali book: Start here, Phone ki reports (5.2), Tareekh · Wallet · Checking (5.3), Background · Excel / PDF (5.4), Sample answers (5.4.2, 5.5), 20 parameters, Inventory (har website screen), Shabdkosh, Rights,
   Universal Filters, Phase 0 (har report / book, har filter, har level), Phase 1 (har master), Phase 2–8 ke mission. Har page ke 8 hisse:
   Kahan hai · Mission · Intention · Screenshots · Definitions · Example · Rules · Checklist.
0a. `guide-5/GUIDE-{BOOK}.md` + `guide-5/pages/*.md` — wahi book text me (App Agent ke liye); `guide-5/data/*.json` — wahi facts machine ke liye.
0b. Phase gate: sirf Phase 0 aur Phase 1 abhi banao. Agla phase tab, jab Owner pichhla Accept kare aur nayi guide aaye.
0c. 5.0.1: website ki 19 bachi reports ab pipeline me (Phase 0 poora); har page par **App look** tasveer (`guide-5/looks/<page>.jpg`) — app me woh
   page aisa dikhna chahiye. Website ke screenshot sirf batate hain website par kahan hai; app ka roop App look aur `10-LOOK.md` se. Poora: `13-CHANGES-5.0.1.md`.
0d. 5.1.0: phone ko **pehli 50 reports**, doosre roop `dikhao` me ("दिखाओ") (`14-CHANGES-5.1.md`). **5.2.0: Naye 25 reports** — Home ka naya khaana `naye`, upar Important (app ki 2nd story); `more` me bhi `dikhao`; poora: `15-CHANGES-5.2.md`. Suchi + baaki ka record: `REPORTS-50.md`. **5.3.0:** Create ke entry-din box par `days` (aaj + pichhle 3 din, Aaj / Kal / Parson / 3 din pehle), Wallet ledger me naam upar narration neeche (`above`), Checking card par `late` ("2 din baad likhi"); poora: `16-CHANGES-5.3.md`. **5.4.0:** Check everything aur Excel / PDF background me (`/jobs`), Naye 25 + har दिखाओ roop par `files`, report `either`, catalog `empty`, Company Insights ke 3 card apni report se milte hain; poora: `17-CHANGES-5.4.md`. **5.4.1:** `GET /jobs/latest/{{kind}}`, wahi kaam dobara shuru = wahi job; Owner ke company band me `company_code` zaroori; report jawab me `either` / `files` (`17-CHANGES-5.4.md` §8). **5.4.2 badlav (version 5.4.1 hi):** bani hui file par haq dobara (403 + wajah, nayi file banao), PDF me Hindi sahi, guide me Sample answers (`17-CHANGES-5.4.md` §9-11). **5.5.0: Aur kaam ki reports (30)** — `naye.groups` me 6 group aur, har ek par `box: "Aur kaam ki reports"`; catalog me 105; files, Check everything, namoone `samples/aur/`; app ka code badle bina dikhti hain; poora: `18-CHANGES-5.5.md`. **5.5.1:** Category Kharch ki line = phone ki entry / wallet ledger; दिखाओ roop ka naam report jaisa ho to website ka khaana saath me ("Audit Trail (Full Reports)"); har दिखाओ roop par `form_of`; Full Reports me From / Period sirf jahan website padhti hai, Site har report me (`18-CHANGES-5.5.md` §6). **5.6.0:** Full Reports me kai site (`site` = multi, `?site=a,b`), reverse entry apni khulti hai (`original`), Home ke upar Pin (`pinned`, `GET/PUT /pins`); poora: `19-CHANGES-5.6.md`.

## Purane pages (4.2.1 tak, ab bhi sahi)

1. `README.md` — kaam kaise hoga, Golden rules, phase ka haal.
2. `05-APP-RULES.md` — Darshan parda, PIN, phone jodna / Unlink, Lock.
3. `01-PIPELINE.md` — har pata, jawab ka dhaancha, number likhne ka dhang (`kind`), error.
4. `02-REPORTS.md` aur `03-GLOBAL-LISTS.md` — har report aur har list.
5. `04-MILAAN.md` — pipeline ka number = website ka number (Report check).
6. `07-CREATE.md` — 13 Create form ke box (§11-13 `01-PIPELINE.md` ke saath).
6a. `11-CHANGES-4.2.1.md` — 4.2.1 me sirf kya juda (4.2 bana chuke hain to pehle yahi); `09-CHANGES-4.2.md` = 4.1 se 4.2; `08-CHANGES-4.1.md` = 4.0 se 4.1.
6b. `10-LOOK.md` aur `look/` — Light / Dark roop, niyam aur 10 namoone ki tasveerein.
7. `06-FINDINGS.md` aur `CHANGELOG.md` — faisle aur badlav.
8. `samples/` — asli jawab ke namoone (sirf test company).

## Guide update ka niyam

- App ke andar likha guide version hamesha `GET /api/owner-app/v1/version` ke `guide_version` se milao.
- Version alag ho to website ke Settings → Android app se **nayi zip download karo**, purani zip hata do, aur `CHANGELOG.md` me naye version ka hissa padh kar hi app badlo.
- Is zip ki koi file haath se mat badlo; guide sirf website wala project badalta hai.

## Is version ki khaas baat

- 5.0: tasveer wali book (`guide-5/`), App Phase 1 Masters ka pipeline (`12-CHANGES-5.0.md`), 2 filter parity. Purana kuch nahi badla.
- Create 13 entry (naye: Site Transfer, Labour, Trip, Kiraya, Fee, Other Income): pehle Jaanch, phir Save; save key dobara = wahi ek entry. Photo 10 tak.
- Draft: 20 tak, 7 din, Keystore se band; kholne par Jaanch dobara, wahi save key. Jaanch ka `mode` (Owner ka "sirf checks" switch).
- Light / Dark roop (frosted glass), Settings me switch Unlink ke bagal me. Checking card par `can_decide`; entry me `read_only`.
- App se edit / delete / cancel / Settings nahi; supplier ka maal sirf Challan se.
- 4.2.1 (sirf juda, kuch nahi badla): saaton purane form ki bhi Jaanch ka namoona (ab 13 ke 13); Report check me `nothing_to_compare`;
  Trip ki Dohra bhaada chetavni Owner ko pichhla bhaada (₹) bhi dikhati hai; Checking ki photo 30 minute tak. Poora: `11-CHANGES-4.2.1.md`.

Is guide me koi PIN, code, phone number ya asli company ka data nahi hai.
"""


FORMS = ["challan", "bill", "payment", "daily-kharch", "govt-receipt", "p2-deal", "p2-receipt", "site-transfer", "labour", "trip", "kiraya", "fee", "other-income"]
GUIDE5 = [f"guide-5/DHARM-GUIDE-{BOOK}.pdf", f"guide-5/GUIDE-{BOOK}.md", "guide-5/data/reports.json", "guide-5/data/masters.json",
          "guide-5/data/inventory.json", "guide-5/data/scorecard.json"]
PARTS = ["## 1. Kahan hai", "## 2. Mission", "## 3. Intention", "## 4. Screenshots", "## 5. Definitions", "## 6. Example", "## 7. Rules", "## 8. Checklist"]
DOCS = ["README.md", "01-PIPELINE.md", "02-REPORTS.md", "03-GLOBAL-LISTS.md", "04-MILAAN.md", "05-APP-RULES.md", "06-FINDINGS.md", "07-CREATE.md",
        "08-CHANGES-4.1.md", "09-CHANGES-4.2.md", "10-LOOK.md", "11-CHANGES-4.2.1.md", "12-CHANGES-5.0.md", "13-CHANGES-5.0.1.md", "14-CHANGES-5.1.md", "15-CHANGES-5.2.md", "16-CHANGES-5.3.md", "17-CHANGES-5.4.md", "18-CHANGES-5.5.md", "19-CHANGES-5.6.md", "20-JAWAB-5.6.md", "21-JAWAB-5.6.md", "REPORTS-50.md", "CHANGELOG.md", "look/design-4.2.json"]
LOOKS = 10


def missing() -> list[str]:
    """4.2.1: what a whole guide must hold — every page, the 10 look pictures, and each of the 13 forms' shape and Jaanch example."""
    need = [*DOCS, *(f"samples/create.{k}.json" for k in FORMS), *(f"samples/create.{k}.jaanch.json" for k in FORMS), *(f"samples/aur/{k}.json" for k in NEW_30)]
    gone = [name for name in need if not (GUIDE / name).is_file()]
    looks = len(list((GUIDE / "look").glob("*.jpg"))) if (GUIDE / "look").is_dir() else 0
    return gone + ([f"look/*.jpg ({looks} of {LOOKS})"] if looks < LOOKS else []) + missing5()


def missing5() -> list[str]:
    """5.0: the book, its facts, every page listed in GUIDE-<BOOK>.md with all 8 parts, each page's phone + laptop screenshot and its app-look picture."""
    gone = [name for name in GUIDE5 if not (GUIDE / name).is_file()]
    index = GUIDE / "guide-5" / f"GUIDE-{BOOK}.md"
    pages = re.findall(r"\]\((pages/[^)]+\.md)\)", index.read_text()) if index.is_file() else []
    for rel in pages:
        page = GUIDE / "guide-5" / rel
        if not page.is_file():
            gone.append(f"guide-5/{rel}")
            continue
        text = page.read_text()
        gone += [f"guide-5/{rel} ({part[3:]})" for part in PARTS if part not in text]
        shots = re.findall(r"\]\(\.\./(shots/[^)]+)\)", text)
        if not ({"laptop", "phone"} <= {s.rsplit("-", 1)[-1].split(".")[0] for s in shots}):
            gone.append(f"guide-5/{rel} (phone + laptop screenshots)")
        gone += [f"guide-5/{s}" for s in shots if not (GUIDE / "guide-5" / s).is_file()]
        looks = re.findall(r"\]\(\.\./(looks/[^)]+)\)", text)   # 5.0.1: the page's app-look picture (how it should look on the phone)
        gone += [f"guide-5/{rel} (app look picture)"] if not looks else [f"guide-5/{s}" for s in looks if not (GUIDE / "guide-5" / s).is_file()]
    return gone + ([] if pages or not index.is_file() else [f"guide-5/GUIDE-{BOOK}.md (no pages)"])


def guide_zip():
    if not GUIDE.is_dir():
        raise HTTPException(404, "The guide files are not on this server. Try again later; if it stays, tell the website team.")
    if gone := missing():
        shown = ", ".join(gone[:4]) + (f" and {len(gone) - 4} more" if len(gone) > 4 else "")
        raise HTTPException(503, f"The guide is not complete on this server (missing: {shown}), so it was not downloaded. Try again later; "
                                 "if it stays, tell the website team.")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"{FOLDER}/START-HERE.md", START_HERE)
        for path in sorted(GUIDE.rglob("*")):
            if path.is_file() and path.name != "guide.html":
                packed = path.suffix in (".jpg", ".pdf", ".woff2")   # already squeezed: stored as is, so the zip is made fast
                archive.write(path, f"{FOLDER}/{path.relative_to(GUIDE).as_posix()}", zipfile.ZIP_STORED if packed else zipfile.ZIP_DEFLATED)
    return buffer.getvalue()
