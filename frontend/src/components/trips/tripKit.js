import axios from '../../services/managedAxios';

const data = promise => promise.then(r => r.data);

export const tripApi = {
  transporters: () => data(axios.get('/api/trip-register/transporters')),
  entries: params => data(axios.get('/api/trip-register/entries', { params })),
  entry: id => data(axios.get(`/api/trip-register/entries/${id}`)),
  save: (body, id) => data(id ? axios.put(`/api/trip-register/entries/${id}`, body) : axios.post('/api/trip-register/entries', body)),
  cancel: (id, reason) => data(axios.post(`/api/trip-register/entries/${id}/cancel`, { reason })),
  challanCheck: challanNo => data(axios.get('/api/trip-register/challan-check', { params: { challan_no: challanNo } })),
  bill: body => data(axios.post('/api/trip-register/bill', body)),
};

export const TR = { create: 'operations.trip_register.create', edit: 'operations.trip_register.edit' };
export const routeText = t => [t.from_place, t.to_place].filter(Boolean).join(' → ') || '—';
const qty = n => Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 4 });
export const linesText = lines => (lines || []).map(l => `${l.item_name} ${qty(l.quantity)} ${l.unit}`).join(', ') || '—';
