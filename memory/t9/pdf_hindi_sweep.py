"""542 before / after: every phone report with Excel / PDF is read once (as the Owner, over the preview address) and drawn twice:
the old way (plain Paragraph) and the new way (pdf_text.para). Pages and every word must be the same. Read only. Usage: python3 pdf_hindi_sweep.py CODE PHONE"""
import asyncio
import sys

import fitz
import httpx

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session
from reportlab.platypus import Paragraph

from owner_app import files, pdf_text, registry
from owner_app.inner import Reader

API = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0]


class HttpReader(Reader):
    def __init__(self, token):
        self.auth, self.sources, self._memo = f"Bearer {token}", [], {}

    async def _call(self, method, path, params, body, extra=None):
        async with httpx.AsyncClient(base_url=API, timeout=200, headers={"Authorization": self.auth}) as client:
            return await client.request(method, path, params=params, json=body)


def words(content):
    doc = fitz.open(stream=content, filetype="pdf")
    return doc.page_count, [w[4] for page in doc for w in page.get_text("words")]


async def main(code, phone):
    s = login_session(code, phone)
    token = s.headers["Authorization"].split(" ", 1)[1]
    user = s.get(f"{API}/api/auth/me", timeout=60).json()
    user = user.get("user", user)
    real = pdf_text.para
    same = differ = skipped = 0
    for rid, spec in registry.REPORTS.items():
        if not spec.get("files") or not spec.get("read") or not registry.allowed(user, spec):
            continue
        try:
            section, ask = await files.whole(HttpReader(token), user, rid, {})
        except Exception as error:   # noqa: BLE001  a report that needs a pick first (site, wallet, party)
            skipped += 1
            print("skip", rid, str(getattr(error, "detail", error))[:90], flush=True)
            continue
        pdf_text.para = lambda text, style: Paragraph(text, style)
        old = words(files.pdf(section, ask))
        pdf_text.para = real
        new = words(files.pdf(section, ask))
        same, differ = same + (old == new), differ + (old != new)
        print("SAME" if old == new else "DIFF", rid, "pages", old[0], new[0], "words", len(old[1]), len(new[1]), flush=True)
    print(code, "same", same, "differ", differ, "skipped", skipped, flush=True)


asyncio.run(main(sys.argv[1], sys.argv[2]))
