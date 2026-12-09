import React, { useEffect, useState } from 'react';
import axios from '../services/managedAxios';
import { Gauge } from 'lucide-react';
import { C } from '../components/CeoLayout';

// Plan 10 Dec: the after-save speed bundle switch — no restart; ENABLED only after 3 days, 200 checks, 0 paise difference.
const api = axios.create({ baseURL: '' });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const CHOICES = [
  ['DISABLED', 'Band (purana tareeka)'],
  ['SHADOW', 'Chupchaap jaanch (naye sire se)'],
  ['CANARY', 'Sirf test companies'],
  ['ENABLED', 'Sab par chalu'],
];

const btn = active => ({ padding: '7px 12px', borderRadius: 8, fontSize: 11, fontWeight: 700, cursor: 'pointer',
  border: `1px solid ${active ? C.blue : C.border}`, background: active ? 'rgba(10,132,255,0.15)' : 'transparent', color: C.text });

export const SpeedSwitchCard = () => {
  const [info, setInfo] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const load = () => api.get('/api/ceo/speed-switch').then(r => { setInfo(r.data); setError(''); })
    .catch(e => setError(e.response?.data?.detail || 'Speed switch nahi khula'));
  useEffect(() => { load(); }, []);

  const choose = async state => {
    setBusy(true);
    try { setInfo((await api.post('/api/ceo/speed-switch', { state })).data); setError(''); }
    catch (e) { setError(e.response?.data?.detail || 'Switch nahi badla'); }
    finally { setBusy(false); }
  };

  const g = info?.gate || {};
  return (
    <div data-testid="speed-switch-card" style={{ background: C.bgCard, border: `1px solid ${C.border}`, borderRadius: 12, padding: 16, marginBottom: 20 }}>
      <p style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 13, fontWeight: 800, color: C.text, margin: 0 }}>
        <Gauge style={{ width: 14, height: 14 }} /> Save ke baad speed — switch
      </p>
      {info && (
        <p data-testid="speed-switch-status" style={{ fontSize: 11, color: C.textSub, margin: '6px 0 10px' }}>
          Abhi: <b>{info.state}</b> ({info.by}) · jaanch {g.checks}/{info.need?.checks} milaan, {g.days}/{info.need?.days} din,
          farak {g.differences} · store: {info.shared_store?.note}
          {info.last_difference && <span data-testid="speed-switch-last-difference"> · aakhri farak: {info.last_difference.path}</span>}
        </p>
      )}
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        {CHOICES.map(([state, label]) => (
          <button key={state} data-testid={`speed-switch-${state.toLowerCase()}`} disabled={busy || (state === 'ENABLED' && !g.passed)}
            onClick={() => choose(state)} style={btn(info?.state === state)}>{label}</button>
        ))}
      </div>
      {error && <p data-testid="speed-switch-error" style={{ fontSize: 11, color: '#ff453a', margin: '8px 0 0' }}>{error}</p>}
    </div>
  );
};
