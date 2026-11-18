import sys, io, hashlib, json
sys.path.insert(0, '/app/backend/tests')
from auth_session_helper import BASE_URL, login_session
from PIL import Image
API = f'{BASE_URL}/api'
s = login_session('FU1750', '9017532522')
print('status', s.get(f'{API}/documents/status').json())
bills = s.get(f'{API}/bills', params={'limit': 3}).json()
bill = (bills.get('bills') or bills.get('items'))[0]
bid = bill['id']; print('bill', bill.get('bill_no'), bill.get('checked_status'))
img = Image.new('RGB', (3000, 2000), (200, 120, 40)); buf = io.BytesIO(); img.save(buf, 'JPEG', quality=90); data = buf.getvalue()
sha = hashlib.sha256(data).hexdigest()
st = s.post(f'{API}/documents/entries/bills/{bid}/uploads', json={'file_name': 'bill photo.jpg', 'size': len(data), 'content_type': 'image/jpeg', 'sha256': sha}).json(); print('start', st)
cs = st['chunk_size']
for i in range(st['total_chunks']):
    r = s.put(f"{API}/documents/uploads/{st['upload_id']}/chunks/{i}", data=data[i*cs:(i+1)*cs], headers={'Content-Type': 'application/octet-stream'}); print('chunk', i, r.status_code, r.text[:80])
r = s.post(f"{API}/documents/uploads/{st['upload_id']}/complete"); print('complete', r.status_code, r.text[:400])
f = r.json()['file']
r2 = s.post(f"{API}/documents/uploads/{st['upload_id']}/complete"); print('complete again', r2.status_code, r2.json().get('duplicate'))
dup = s.post(f'{API}/documents/entries/bills/{bid}/uploads', json={'file_name': 'x.jpg', 'size': len(data), 'content_type': 'image/jpeg', 'sha256': sha}).json(); print('dup', dup.get('duplicate'))
lst = s.get(f'{API}/documents/entries/bills/{bid}').json(); print('list', lst['count'], lst['can_add'], lst['can_remove'], lst['locked'])
t = s.get(f"{API}/documents/files/{f['id']}/thumb", params={'module': 'bills', 'entity_id': bid}); print('thumb', t.status_code, t.headers.get('content-type'), len(t.content), t.headers.get('etag'))
t2 = s.get(f"{API}/documents/files/{f['id']}/thumb", params={'module': 'bills', 'entity_id': bid}, headers={'If-None-Match': t.headers.get('etag')}); print('304?', t2.status_code)
o = s.get(f"{API}/documents/files/{f['id']}/original", params={'module': 'bills', 'entity_id': bid, 'download': 'true'}); print('orig', o.status_code, len(o.content) == len(data), hashlib.sha256(o.content).hexdigest() == sha, o.headers.get('content-disposition'))
bad = s.post(f'{API}/documents/entries/bills/{bid}/uploads', json={'file_name': 'a.exe', 'size': 10, 'content_type': 'application/x-msdownload'}); print('bad type', bad.status_code)
ro = login_session('FU1750', '9017532604')
print('readonly list', ro.get(f'{API}/documents/entries/bills/{bid}').status_code, 'readonly add', ro.post(f'{API}/documents/entries/bills/{bid}/uploads', json={'file_name': 'a.jpg', 'size': 10, 'content_type': 'image/jpeg'}).status_code)
d = s.delete(f"{API}/documents/entries/bills/{bid}/files/{f['id']}"); print('remove', d.status_code, d.text)
print('after', s.get(f'{API}/documents/entries/bills/{bid}').json()['count'])
print('gone', s.get(f"{API}/documents/files/{f['id']}/thumb", params={'module': 'bills', 'entity_id': bid}).status_code)
