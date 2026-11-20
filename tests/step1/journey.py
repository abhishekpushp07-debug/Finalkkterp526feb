"""Step 1 journey (challan number + vehicle number) on the throwaway company "Step One Test Co" (ST7301).
Re-runnable: every run makes its own site, parties and item (names carry the run tag) and checks only those.
Writes /app/test_reports/step1/journey.json. Nothing is deleted by this script."""
import io
import json
import sys
from datetime import datetime
from pathlib import Path

import requests
from dotenv import dotenv_values

BASE = dotenv_values('/app/frontend/.env')['REACT_APP_BACKEND_URL'].rstrip('/')
OUT = Path('/app/test_reports/step1')
OUT.mkdir(parents=True, exist_ok=True)
RESULTS, IDS = [], {}


def check(label, ok, detail=''):
    RESULTS.append({'check': label, 'pass': bool(ok), 'detail': str(detail)[:300]})
    print(('PASS' if ok else 'FAIL'), label, '' if ok else detail)


s = requests.Session()
s.headers['Content-Type'] = 'application/json'


def call(method, path, expect=None, **kw):
    r = s.request(method, BASE + path, timeout=120, **kw)
    if expect and r.status_code != expect:
        print('UNEXPECTED', method, path, r.status_code, r.text[:400])
    return r


TAG = datetime.now().strftime('%H%M%S')
r = call('POST', '/api/auth/login', json={'company_code': 'ST7301', 'phone': '9111107301'})
if r.status_code != 200:
    r = call('POST', '/api/auth/signup/company', json={'company_name': 'Step One Test Co', 'phone': '9111107301', 'owner_name': 'Step1 Owner', 'owner_digits_4': '7301'})
if r.status_code != 200:
    sys.exit(f'login/signup failed {r.status_code} {r.text[:300]}')
IDS.update(company_code='ST7301', run=TAG)
s.headers['Authorization'] = 'Bearer ' + r.json()['token']
call('GET', '/api/party-types', 200)
call('GET', '/api/bill-types')

# Masters through the normal APIs (owner's own lists; nothing is seeded).
cat = call('POST', '/api/masters/item-categories', 200, json={'name': f'S1 Cement {TAG}', 'kind': 'material'}).json()['category']
unit = call('POST', '/api/masters/units', 200, json={'name': f'Bag {TAG}', 'symbol': f'bag{TAG}', 'unit_type': 'count', 'item_category_ids': [cat['id']]}).json()['unit']
item = call('POST', '/api/items', 200, json={'name': f'S1 Cement 53 {TAG}', 'category_id': cat['id']}).json()
item = item.get('item', item)
project = call('POST', '/api/projects', 200, json={'name': f'S1 Project {TAG}', 'code': f'P{TAG}'}).json()
project = project.get('project', project)
site = call('POST', '/api/sites', 200, json={'project_id': project['id'], 'name': f'S1 Site {TAG}', 'code': f'S{TAG}'}).json()
site = site.get('site', site)
party = call('POST', '/api/parties', 200, json={'party_type': 'supplier', 'name': f'S1 Supplier {TAG}', 'item_category_ids': [cat['id']]}).json()
party = party.get('party', party)
party2 = call('POST', '/api/parties', 200, json={'party_type': 'supplier', 'name': f'S1 Supplier Two {TAG}', 'item_category_ids': [cat['id']]}).json()
party2 = party2.get('party', party2)
IDS.update(site=site['id'], party=party['id'], party2=party2['id'], item=item['id'])
UNIT, SITE = unit['symbol'], {'site_id': site['id']}


def challan(number, vehicle=None, qty=10, rate=100, party_id=None, **extra):
    amount = qty * rate
    body = {'challan_date': '2026-11-20', 'site_id': site['id'], 'party_id': party_id or party['id'], 'party_type': 'supplier',
            'vehicle_no': vehicle, 'line_items': [{'item_id': item['id'], 'item_name': item['name'], 'unit': UNIT, 'quantity': qty, 'rate': rate, 'amount': amount}],
            'grand_total': amount, **extra}
    if number is not None:
        body['company_challan_no'] = number
    return body


def bill(refs=None, qty=5, rate=100, **extra):
    amount = qty * rate
    body = {'bill_date': '2026-11-20', 'bill_type': 'supplier_bill', 'site_id': site['id'], 'party_id': party['id'], 'party_type': 'supplier',
            'line_items': [{'item_id': item['id'], 'item_name': item['name'], 'unit': UNIT, 'quantity': qty, 'rate': rate, 'amount': amount,
                            'tax_percent': 0, 'tax_amount': 0, 'total_amount': amount}],
            'subtotal': amount, 'total_amount': amount, 'grand_total': amount, **extra}
    if refs is not None:
        body['challan_refs'] = refs
    return body


def stock():
    rows = call('GET', '/api/inventory/stock', 200, params=SITE).json()['stocks']
    return round(sum(x.get('quantity') or 0 for x in rows), 4)


def count(kind):
    return call('GET', f'/api/{kind}', 200, params=SITE).json()['total']


def sheet_text(report_type):
    import openpyxl
    x = call('GET', '/api/reports/export/excel', params={'report_type': report_type, 'from_date': '2026-11-01', 'to_date': '2026-11-30', **SITE})
    if x.status_code != 200:
        return f'HTTP {x.status_code} {x.text[:200]}'
    book = openpyxl.load_workbook(io.BytesIO(x.content))
    return '\n'.join(' | '.join('' if c is None else str(c) for c in row) for ws in book for row in ws.iter_rows(values_only=True))


# ── Challan ──
r = call('POST', '/api/challans', json=challan(None))
check('challan without Company Challan No is refused (400)', r.status_code == 400, r.text)
r = call('POST', '/api/challans', json=challan('   '))
check('challan with blank Company Challan No is refused (400)', r.status_code == 400, r.text)
check('refused challans took no system number and no stock', stock() == 0 and count('challans') == 0)

r = call('POST', '/api/challans', 200, json=challan(' a/118-b ', vehicle=' gj01 zz 9999 '))
c1 = r.json()['challan']
IDS['c1'] = c1['id']
check('challan saves with Company Challan No; letters, digits, / and - kept as typed', c1.get('company_challan_no') == 'a/118-b', c1.get('company_challan_no'))
check('system challan number is generated by the system', str(c1.get('challan_no', '')).startswith('CH'), c1.get('challan_no'))
check('vehicle not in Vehicle master saves, in capital letters', c1.get('vehicle_no') == 'GJ01 ZZ 9999', c1.get('vehicle_no'))
check('stock received once (10)', stock() == 10, stock())

r = call('POST', '/api/challans', 200, json=challan('4521'))
c2 = r.json()['challan']
IDS['c2'] = c2['id']
check('challan saves with empty vehicle', r.status_code == 200 and not c2.get('vehicle_no'), c2.get('vehicle_no'))

r = call('POST', '/api/challans', json=challan('A/118-B', qty=3))
d = r.json().get('detail') if r.status_code == 409 else None
check('same number, same party (any letter case) -> warning 409 before save', isinstance(d, dict) and d.get('code') == 'duplicate_company_challan_no', r.text)
m = (d or {}).get('matches') or [{}]
check('warning shows earlier challan date, System Challan No and amount', m[0].get('challan_no') == c1['challan_no'] and m[0].get('date') == '2026-11-20' and m[0].get('amount') == 1000, m)
check('warning saved nothing (2 challans, stock 20)', count('challans') == 2 and stock() == 20, stock())
r = call('POST', '/api/challans', 200, json=challan('A/118-B', qty=3, confirm_duplicate=True))
c3 = r.json()['challan']
IDS['c3'] = c3['id']
check('"Phir bhi save karo" saves the duplicate', r.status_code == 200 and stock() == 23, stock())
r = call('POST', '/api/challans', 200, json=challan('a/118-b', qty=1, party_id=party2['id']))
check('same number on ANOTHER party needs no warning', r.status_code == 200, r.text)
IDS['c4'] = r.json()['challan']['id']

# edit
r = call('PUT', f"/api/challans/{c2['id']}", json=challan(None))
check('edit without Company Challan No is refused (400)', r.status_code == 400, r.text)
r = call('PUT', f"/api/challans/{c2['id']}", 200, json=challan('4521', vehicle='mh12 q 7'))
got = call('GET', f"/api/challans/{c2['id']}").json()['challan']
check('edit keeps number, adds vehicle (capital), system number unchanged, amount unchanged',
      got['company_challan_no'] == '4521' and got['vehicle_no'] == 'MH12 Q 7' and got['challan_no'] == c2['challan_no'] and got['grand_total'] == 1000, got)
r = call('PUT', f"/api/challans/{c2['id']}", json=challan('a/118-b'))
check('edit to a number another challan of the party has -> warning 409', r.status_code == 409 and r.json()['detail']['code'] == 'duplicate_company_challan_no', r.text)
got = call('GET', f"/api/challans/{c2['id']}").json()['challan']
check('warned edit changed nothing', got['company_challan_no'] == '4521', got['company_challan_no'])

# list + search
rows = call('GET', '/api/challans', params=SITE).json()['challans']
check('challan list carries both numbers and vehicle', all('challan_no' in x and 'company_challan_no' in x for x in rows) and any(x.get('vehicle_no') == 'GJ01 ZZ 9999' for x in rows))
for text, want in (('4521', {c2['id']}), ('zz 9999', {c1['id']}), ('118-b', {c1['id'], c3['id'], IDS['c4']}), (c2['challan_no'], {c2['id']}), ('nope-xyz', set())):
    found = {x['id'] for x in call('GET', '/api/challans', params={'search': text, **SITE}).json()['challans']}
    check(f'challan list search "{text}"', found == want, found)

# ── Bill, typed challan lines ──
r = call('POST', '/api/bills', 200, json=bill())
b0 = r.json()['bill']
check('bill without the Challans section saves (optional)', r.status_code == 200 and b0.get('challan_refs') == [], b0.get('challan_refs'))
r = call('POST', '/api/bills', json=bill([{'company_challan_no': '', 'vehicle_no': 'KA01'}]))
check('added challan line without number is refused (400)', r.status_code == 400, r.text)
r = call('POST', '/api/bills', json=bill([{'company_challan_no': 'X1'}, {'company_challan_no': 'x1'}]))
check('same number twice on one bill is refused (400)', r.status_code == 400, r.text)
refs = [{'company_challan_no': 'B-701', 'vehicle_no': 'rj14 ga 1'}, {'company_challan_no': 'B-702', 'vehicle_no': 'RJ14 GA 2'}, {'company_challan_no': 'B-703'}]
r = call('POST', '/api/bills', 200, json=bill(refs))
b1 = r.json()['bill']
IDS['b1'] = b1['id']
got = call('GET', f"/api/bills/{b1['id']}").json()['bill']
check('bill with 3 challan lines (2 with vehicle, 1 without) saves and reads back',
      [(x['company_challan_no'], x['vehicle_no'], x['system_challan_no']) for x in got['challan_refs']] == [('B-701', 'RJ14 GA 1', ''), ('B-702', 'RJ14 GA 2', ''), ('B-703', '', '')], got['challan_refs'])
check('bill amount untouched by challan lines', got['grand_total'] == 500 and got['total_amount'] == 500, got['grand_total'])
row = next(x for x in call('GET', '/api/bills', params=SITE).json()['bills'] if x['id'] == b1['id'])
check('bill list shows all challan and vehicle numbers', row['company_challan_nos'] == 'B-701, B-702, B-703' and row['vehicle_nos'] == 'RJ14 GA 1, RJ14 GA 2', row)
for text, want in (('b-702', {b1['id']}), ('ga 2', {b1['id']}), (b1['bill_no'], {b1['id']}), ('zzz-none', set())):
    found = {x['id'] for x in call('GET', '/api/bills', params={'search': text, **SITE}).json()['bills']}
    check(f'bill list search "{text}"', found == want, found)

r = call('POST', '/api/bills', json=bill([{'company_challan_no': 'b-702'}]))
d = r.json().get('detail') if r.status_code == 409 else {}
check('challan number already on another bill of the party -> warning', d.get('code') == 'bill_challan_warnings' and [x['type'] for x in d['matches']] == ['on_other_bill'] and d['matches'][0]['bill_no'] == b1['bill_no'], r.text)
before_stock = stock()
r = call('POST', '/api/bills', json=bill([{'company_challan_no': '4521'}]))
d = r.json().get('detail') if r.status_code == 409 else {}
check('direct bill with a number of a challan already in the system -> warning naming that challan',
      d.get('code') == 'bill_challan_warnings' and d['matches'][0]['type'] == 'challan_in_system' and d['matches'][0]['challan_no'] == c2['challan_no'], r.text)
check('warnings saved no bill and moved no stock', stock() == before_stock and count('bills') == 2, stock())
r = call('POST', '/api/bills', 200, json=bill([{'company_challan_no': 'b-702'}], confirm_challan_warnings=True))
IDS['b2'] = r.json()['bill']['id']
check('"Phir bhi save karo" saves the bill', r.status_code == 200)

# edit a direct bill: unchanged lines do not warn again; removing a line works
edit = bill([{'company_challan_no': 'B-701', 'vehicle_no': 'RJ14 GA 1'}, {'company_challan_no': 'B-703', 'vehicle_no': 'dl1 c 22'}], correction_reason='line hatayi')
r = call('PUT', f"/api/bills/{b1['id']}", 200, json=edit)
got = call('GET', f"/api/bills/{b1['id']}").json()['bill']
check('bill edit: line removed, vehicle added, no warning for its own numbers',
      r.status_code == 200 and [(x['company_challan_no'], x['vehicle_no']) for x in got['challan_refs']] == [('B-701', 'RJ14 GA 1'), ('B-703', 'DL1 C 22')], got['challan_refs'])
legacy = bill(correction_reason='purana client')
r = call('PUT', f"/api/bills/{b1['id']}", 200, json=legacy)
got = call('GET', f"/api/bills/{b1['id']}").json()['bill']
check('an older client that does not send challan lines keeps them', len(got['challan_refs']) == 2, got['challan_refs'])

# ── Convert to bill ──
call('POST', f"/api/challans/{c1['id']}/approve", 200)
before_stock = stock()
r = call('POST', f"/api/challans/{c1['id']}/convert-to-bill", 200, json={'bill_date': '2026-11-20'})
cb = r.json()['bill']
IDS['cb'] = cb['id']
got = call('GET', f"/api/bills/{cb['id']}").json()['bill']
check('bill made from a challan shows that challan\'s Company No, System No and vehicle',
      got['challan_refs'] == [{'company_challan_no': 'a/118-b', 'system_challan_no': c1['challan_no'], 'vehicle_no': 'GJ01 ZZ 9999', 'challan_id': c1['id']}], got['challan_refs'])
check('conversion added no stock', stock() == before_stock, stock())
conv = {**bill(qty=10), 'challan_refs': [{'company_challan_no': 'HACK-1', 'vehicle_no': 'XX'}], 'correction_reason': 'koshish', 'due_date': '2026-11-25'}
r = call('PUT', f"/api/bills/{cb['id']}", json=conv)
got = call('GET', f"/api/bills/{cb['id']}").json()['bill']
check('numbers of a converted bill cannot be changed on the bill', got['challan_refs'][0]['company_challan_no'] == 'a/118-b' and got['challan_refs'][0]['vehicle_no'] == 'GJ01 ZZ 9999', (r.status_code, got['challan_refs']))
found = {x['id'] for x in call('GET', '/api/bills', params={'search': 'a/118', **SITE}).json()['bills']}
check('bill list search finds a converted bill by its challan\'s Company No', found == {cb['id']}, found)
found = {x['id'] for x in call('GET', '/api/bills', params={'search': 'zz 9999', **SITE}).json()['bills']}
check('bill list search finds a converted bill by its challan\'s vehicle', found == {cb['id']}, found)

# ── Checking, reports, exports ──
pending = call('GET', '/api/checking/pending').json()['entries']
pc = next((e for e in pending if e['id'] == c2['id']), {})
pb = next((e for e in pending if e['id'] == cb['id']), {})
check('Checking list: challan carries its Company No, converted bill carries its challan numbers',
      pc.get('company_challan_no') == '4521' and pb.get('company_challan_nos') == 'a/118-b' and pb.get('system_challan_nos') == c1['challan_no'], (pc.get('company_challan_no'), pb.get('company_challan_nos')))
reg = call('GET', '/api/reports/challan-register', params={'from_date': '2026-11-01', 'to_date': '2026-11-30', **SITE}).json()
crow = next((x for x in reg['sections']['challans'] if x['source_id'] == c2['id']), {})
check('Challan Register row has System Challan No, Company Challan No and Vehicle No',
      crow.get('challan_no') == c2['challan_no'] and crow.get('company_challan_no') == '4521' and crow.get('vehicle_no') == 'MH12 Q 7', crow)
check('Challan Register total = sum of the 3 supplier-one + 1 supplier-two challans', reg['sections']['summary']['challan_amount'] == 1000 + 1000 + 300 + 100, reg['sections']['summary'])
breg = call('GET', '/api/reports/bill-register', params={'from_date': '2026-11-01', 'to_date': '2026-11-30', **SITE}).json()
by = {x['source_id']: x for x in breg['sections']['bills']}
check('Bill Register: typed bill shows all its challan and vehicle numbers',
      by[b1['id']]['company_challan_no'] == 'B-701, B-703' and by[b1['id']]['vehicle_no'] == 'RJ14 GA 1, DL1 C 22' and by[b1['id']]['challan_no'] == '', by[b1['id']])
check('Bill Register: converted bill shows System + Company No + vehicle of its challan',
      by[cb['id']]['challan_no'] == c1['challan_no'] and by[cb['id']]['company_challan_no'] == 'a/118-b' and by[cb['id']]['vehicle_no'] == 'GJ01 ZZ 9999', by[cb['id']])
check('Bill Register total = 500 + 500 + 500 + 1000', breg['sections']['summary']['invoice_amount'] == 2500, breg['sections']['summary'])
for kind, text, want in (('challans', '4521', c2['id']), ('challans', 'mh12 q', c2['id']), ('bills', 'b-703', b1['id']), ('bills', 'dl1 c', b1['id'])):
    cards = call('GET', f'/api/detailed-reports/{kind}', params={'keyword': text, 'date_from': '2026-11-01', 'date_to': '2026-11-30', 'sites': site['id']}).json().get('cards', [])
    check(f'Detailed {kind} report keyword "{text}" finds the entry', [c['id'] for c in cards] == [want], [c.get('id') for c in cards])
mm = call('GET', '/api/reports/operations/mismatch-report', params={'from_date': '2026-11-01', 'to_date': '2026-11-30', **SITE}).json()
rows = [x for k in ('mismatches', 'part_billed', 'unbilled', 'matched') for x in mm.get('sections', {}).get(k, [])]
check('Challan-Bill Mismatch rows carry both numbers', bool(rows) and all('company_challan_no' in x and 'challan_no' in x for x in rows), rows[:1])
grn = call('GET', '/api/reports/inventory/grn-register', params={'from_date': '2026-11-01', 'to_date': '2026-11-30', **SITE})
if grn.status_code == 200:
    grows = grn.json()['sections']['register']
    one = next((x for x in grows if x.get('original_source_id') == c2['id']), {})
    check('GRN Register row of a challan receipt shows Company Challan No and vehicle', one.get('company_challan_no') == '4521' and one.get('vehicle_no') == 'MH12 Q 7', one)
else:
    check('GRN Register reachable', False, grn.status_code)
un = call('GET', '/api/simple-reports/suppliers/unchecked', params={'site_ids': site['id']}).json()
entries = un.get('sections', {}).get('entries', [])
one = next((x for x in entries if x.get('entry_id') == c2['id']), {})
check('Supplier Unchecked List: challan row carries Company Challan No', one.get('company_challan_no') == '4521', one or un.keys())
x = sheet_text('challan-register')
check('Challan Register Excel has both number columns, the typed number and the vehicle', all(t in x for t in ('Company Challan No', 'System Challan No', 'Vehicle No', '4521', 'MH12 Q 7', c2['challan_no'])), x[:400])
x = sheet_text('bill-register')
check("Bill Register Excel has the bill's challan and vehicle numbers", all(t in x for t in ('Company Challan No', 'System Challan No', 'B-701, B-703', 'DL1 C 22', c1['challan_no'], 'a/118-b')), x[:400])

# ── GRN vehicle is plain typed text ──
g = call('POST', '/api/inventory/grn', json={'grn_date': '2026-11-20', 'site_id': site['id'], 'party_id': party['id'], 'vehicle_no': 'up32 kk 5',
                                             'items': [{'item_id': item['id'], 'item_name': item['name'], 'unit': UNIT, 'quantity': 2, 'rate': 100, 'amount': 200}]})
gd = g.json() if g.status_code == 200 else {}
gd = gd.get('grn', gd.get('transaction', gd))
check('GRN saves a typed vehicle that is not in the Vehicle master (capital letters)', g.status_code == 200 and gd.get('vehicle_no') == 'UP32 KK 5', g.text[:300])

fails = [x for x in RESULTS if not x['pass']]
(OUT / 'journey.json').write_text(json.dumps({'company_code': IDS['company_code'], 'ids': IDS, 'checks': len(RESULTS), 'failed': len(fails), 'results': RESULTS}, indent=1))
print(f"\n{len(RESULTS)} checks, {len(fails)} failed -> {OUT / 'journey.json'}")
