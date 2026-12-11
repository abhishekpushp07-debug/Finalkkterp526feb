"""The App Agent guide (docs/owner-app) as one .zip for the Owner, with a START-HERE note on top."""
import io
import zipfile
from pathlib import Path

from fastapi import HTTPException

from . import GUIDE_VERSION, PIPELINE

GUIDE = Path(__file__).resolve().parents[2] / "docs" / "owner-app"
FOLDER = f"dharm-app-guide-{GUIDE_VERSION}"

START_HERE = f"""# START HERE — "धर्म" owner app ka guide

Pipeline: `{PIPELINE}` · Guide version: **{GUIDE_VERSION}**

Yeh zip us App Agent ke liye hai jo Android app **"धर्म"** banayega. App reports padhta hai, aur v4 se website ke apne save se 7 entry (photo ke saath) aur Checking karta hai.

## Padhne ka kram

1. `README.md` — kaam kaise hoga, Golden rules, phase ka haal.
2. `05-APP-RULES.md` — Darshan parda, PIN, phone jodna / Unlink, Lock.
3. `01-PIPELINE.md` — har pata, jawab ka dhaancha, number likhne ka dhang (`kind`), error.
4. `02-REPORTS.md` aur `03-GLOBAL-LISTS.md` — har report aur har list.
5. `04-MILAAN.md` — pipeline ka number = website ka number (Report check).
6. `07-CREATE.md` — 7 Create form ke box (§11-13 `01-PIPELINE.md` ke saath).
6a. `08-CHANGES-4.1.md` — 4.1 me sirf kya badla (pehle yahi padhiye agar 4.0 bana chuke hain).
7. `06-FINDINGS.md` aur `CHANGELOG.md` — faisle aur badlav.
8. `samples/` — asli jawab ke namoone (sirf test company).

## Guide update ka niyam

- App ke andar likha guide version hamesha `GET /api/owner-app/v1/version` ke `guide_version` se milao.
- Version alag ho to website ke Settings → Android app se **nayi zip download karo**, purani zip hata do, aur `CHANGELOG.md` me naye version ka hissa padh kar hi app badlo.
- Is zip ki koi file haath se mat badlo; guide sirf website wala project badalta hai.

## Is version ki khaas baat

- Home = 35 report (`/catalog` ka `home`), baaki "Aur reports"; 13 naye register.
- Create (7 entry): pehle Jaanch, phir Save; save key dobara = wahi ek entry. Photo 10 tak, phone par chhoti karke. Checking: 30 second, confirm, reason.
- App se edit / delete / cancel / Settings nahi; supplier ka maal sirf Challan se.

Is guide me koi PIN, code, phone number ya asli company ka data nahi hai.
"""


def guide_zip():
    if not GUIDE.is_dir():
        raise HTTPException(404, "The guide files are not on this server")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"{FOLDER}/START-HERE.md", START_HERE)
        for path in sorted(GUIDE.rglob("*")):
            if path.is_file():
                archive.write(path, f"{FOLDER}/{path.relative_to(GUIDE).as_posix()}")
    return buffer.getvalue()
