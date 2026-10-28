"""194 evidence isolation; imported journey helpers never save original journals."""
import hashlib
import json
import sys
from pathlib import Path
import trade_ui_journey as t

OUT = t.ROOT / 'trade_ui194'
OUT.mkdir(exist_ok=True)
JOURNALS = [t.FILE, t.ROOT/'supplier_ledger_journey.json', t.ROOT/'trade_journey.json']
DIGESTS = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in JOURNALS}
t.OUT = OUT
CHECKS = []
def save():
    (OUT/'checks.json').write_text(json.dumps(CHECKS, indent=2, default=str))
def check(label, actual, expected=True):
    ok = actual == expected
    CHECKS.append(dict(label=label, actual=actual, expected=expected, passed=ok))
    save()
    print(('PASS ' if ok else 'FAIL ')+label+': '+str(actual), flush=True)
    return ok
t.save = save
t.check = check
original_req = t.req
def req(s, method, *args, **kwargs):
    assert method == 'GET', '194 prohibits financial writes/replays'
    return original_req(s, method, *args, **kwargs)
t.req = req
original_context = t.context
UI_TRAFFIC = []
async def context(browser, session):
    c = await original_context(browser, session)
    def record(request):
        if '/api/' in request.url:
            UI_TRAFFIC.append({'method':request.method,'url':request.url})
            (OUT/(sys.argv[1]+'_api_traffic.json')).write_text(json.dumps(UI_TRAFFIC,indent=2))
    c.on('request',record)
    return c
t.context = context
def immutable():
    now = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in JOURNALS}
    assert now == DIGESTS
    (OUT/'journal_immutability.json').write_text(json.dumps(now, indent=2))

import trade_ui193_resume as resume
t.OUT = OUT  # The legacy resume import sets this to193; redirect screenshots too.
resume.OUT = OUT
resume.RESULT = OUT/'ui_results.json'
resume.R = {'passed': [], 'failed': [], 'autofill': {}}
def resume_save():
    resume.RESULT.write_text(json.dumps(resume.R, indent=2, default=str))
    save()
resume.save = resume_save
