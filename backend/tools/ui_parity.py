"""UI parity snapshot (AGENTS.md): log in, open each screen, keep its visible text and test ids. Read-only.
Usage: python tools/ui_parity.py <label> [path ...]   then   python tools/ui_parity.py --diff <a.json> <b.json>"""
import asyncio
import json
import re
import sys
from pathlib import Path

from playwright.async_api import async_playwright

OUT = Path("/app/memory/parity")
URL = next(line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL="))
PIN = next(line.split("`")[1] for line in open("/app/memory/test_credentials.md") if line.startswith("TEST_LOGIN_PIN"))
LOGIN = ("ST7301", "9111107301")
SCREENS = {"/company-report": "company-grand-cumulative", "/dashboard?insights=1": "company-insights-shell"}
TIME = re.compile(r"\b\d{1,2}:\d{2}(:\d{2})?\s*(AM|PM|am|pm)?\b")
REACT_ID = re.compile(r"-?_r_[0-9a-z]+_")


async def screen(page: object, path: str, ready: str) -> dict:
    await page.goto(URL + path)
    await page.wait_for_selector(f'[data-testid="{ready}"]', timeout=120000)
    await page.wait_for_timeout(4000)
    text = await page.evaluate("document.body.innerText")
    ids = await page.evaluate("[...document.querySelectorAll('[data-testid]')].map(e => e.dataset.testid)")
    return {"text": TIME.sub("<time>", text).split("\n"), "testids": sorted(ids)}


async def snapshot(paths: list[str]) -> dict:
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page(viewport={"width": 1920, "height": 1000})
        await page.goto(URL + "/login")
        await page.fill('[data-testid="login-company-code"]', LOGIN[0])
        await page.fill('[data-testid="login-phone"]', LOGIN[1])
        await page.locator('[data-testid="login-phone"]').press("Tab")
        await page.keyboard.type(PIN)
        await page.click('[data-testid="login-submit"]')
        await page.wait_for_timeout(6000)
        out = {path: await screen(page, path, SCREENS.get(path, "app-shell")) for path in paths}
        await browser.close()
        return out


def diff(a: Path, b: Path) -> int:
    left, right = json.loads(a.read_text()), json.loads(b.read_text())
    for side in (left, right):
        for v in side.values():
            v["testids"] = sorted(REACT_ID.sub("", i) for i in v["testids"])
    bad = 0
    for path in left.keys() | right.keys():
        x, y = left.get(path, {}), right.get(path, {})
        for key in ("text", "testids"):
            if x.get(key) != y.get(key):
                bad += 1
                gone, new = set(x.get(key, [])) - set(y.get(key, [])), set(y.get(key, [])) - set(x.get(key, []))
                print(f"DIFF {path} {key}: only before {sorted(gone)[:10]} only after {sorted(new)[:10]}")
    print(f"{len(left)} screens, {bad} differ")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1] == "--diff":
        sys.exit(diff(Path(sys.argv[2]), Path(sys.argv[3])))
    data = asyncio.run(snapshot(sys.argv[2:] or list(SCREENS)))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"ui_{sys.argv[1]}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print({k: (len(v["text"]), len(v["testids"])) for k, v in data.items()})
