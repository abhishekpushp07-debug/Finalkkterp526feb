"""Checked-lock, multi-part, PDF and cross-company checks for the document pipeline (cleans up after itself)."""
import sys, io, os, hashlib
sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session
from PIL import Image
API = f'{BASE_URL}/api'

def upload(s, module, eid, data, name, ctype):
    st = s.post(f'{API}/documents/entries/{module}/{eid}/uploads', json={'file_name': name, 'size': len(data), 'content_type': ctype, 'sha256': hashlib.sha256(data).hexdigest()})
    if st.status_code != 200: return st.status_code, st.text[:120]
    st = st.json()
    if st['duplicate']: return 'dup', st['file']
    cs = st['chunk_size']
    for i in range(st['total_chunks']):
        r = s.put(f"{API}/documents/uploads/{st['upload_id']}/chunks/{i}", data=data[i*cs:(i+1)*cs], headers={'Content-Type': 'application/octet-stream'})
        assert r.status_code == 200, r.text
    r = s.post(f"{API}/documents/uploads/{st['upload_id']}/complete")
    return r.status_code, (r.json().get('file') if r.ok else r.text[:160]), st['total_chunks']

owner, acct = login_session('JO2026', '9000000201'), login_session('JO2026', '9000000202')
fu = login_session('FU1750', '9017532522')
bills = owner.get(f'{API}/bills', params={'limit': 50}).json()
rows = bills.get('bills') or bills.get('items')
checked = next(b for b in rows if b.get('checked_status') == 'checked')
print('checked bill', checked['bill_no'])
img = Image.frombytes('RGB', (1100, 900), os.urandom(1100 * 900 * 3)); buf = io.BytesIO(); img.save(buf, 'PNG'); big = buf.getvalue()
code, f, parts = upload(acct, 'bills', checked['id'], big, 'TEST noise.png', 'image/png'); print('accountant add to checked bill', code, parts, f and f.get('width'))
lst = acct.get(f"{API}/documents/entries/bills/{checked['id']}").json(); print('acct view: can_remove', lst['can_remove'], 'locked', lst['locked'], lst['lock_note'])
r = acct.delete(f"{API}/documents/entries/bills/{checked['id']}/files/{f['id']}"); print('acct remove on checked', r.status_code, r.json().get('detail'))
pdf = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF"
code2, f2, _ = upload(acct, 'bills', checked['id'], pdf, 'TEST invoice.pdf', 'application/pdf'); print('pdf', code2, f2 and (f2['kind'], f2['has_thumb']))
fake = b"MZ" + os.urandom(2000)
print('fake exe as jpg', upload(acct, 'bills', checked['id'], fake, 'evil.jpg', 'image/jpeg')[:2])
print('cross company list', fu.get(f"{API}/documents/entries/bills/{checked['id']}").status_code,
      'cross company file', fu.get(f"{API}/documents/files/{f['id']}/thumb", params={'module': 'bills', 'entity_id': checked['id']}).status_code)
print('bad module', owner.get(f"{API}/documents/entries/sites/{checked['id']}").status_code)
for x in (f, f2):
    r = owner.delete(f"{API}/documents/entries/bills/{checked['id']}/files/{x['id']}"); print('owner remove', r.status_code)
print('left', owner.get(f"{API}/documents/entries/bills/{checked['id']}").json()['count'])
