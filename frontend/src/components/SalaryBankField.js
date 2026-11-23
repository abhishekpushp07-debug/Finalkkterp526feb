import { BACKEND_URL } from '../services/backendUrl';
import React, { useEffect, useState } from 'react';
import axios from '../services/managedAxios';
import { useAuth } from '../context/AuthContext';

export const SalaryBankField = ({ mode, value, onChange, testId }) => {
  const { token } = useAuth();
  const [banks, setBanks] = useState([]);
  const [error, setError] = useState('');
  useEffect(() => {
    axios.get(`${BACKEND_URL}/api/bank-accounts`, { headers: { Authorization: `Bearer ${token}` } })
      .then(r => setBanks(r.data.accounts || r.data.bank_accounts || []))
      .catch(() => setError('Bank accounts could not be loaded'));
  }, [token]);
  if (mode === 'cash') return null;
  return <div className="space-y-1 min-w-0"><label htmlFor={testId} className="text-xs text-slate-500">Bank account *</label>
    <select id={testId} data-testid={testId} required value={value || ''} onChange={e => onChange(e.target.value)} className="w-full rounded-md border h-10 px-2 min-w-0 bg-white">
      <option value="">Select bank</option>{banks.map(b => <option key={b.id} value={b.id}>{b.bank_name} · {(b.account_no || '').slice(-4)}</option>)}
    </select>{error && <p role="alert" data-testid={`${testId}-error`} className="text-xs text-red-700">{error}</p>}
  </div>;
};