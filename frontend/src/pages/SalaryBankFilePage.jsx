// Salary Phase 2 (B2): Bank salary file (Axis / SBI). Make the file, upload it on the bank site, then "Bank ne pay kiya".
import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Landmark } from 'lucide-react';
import axios from '../services/managedAxios';
import { Button } from '../components/ui/button';
import { BankFileMake } from '../components/salary/BankFileMake';
import { BankFileList } from '../components/salary/BankFileList';
import { words } from '../components/salary/BankFileParts';
import { BACKEND_URL } from '../services/backendUrl';

const api = axios.create({ baseURL: BACKEND_URL });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

export default function SalaryBankFilePage() {
  const navigate = useNavigate();
  const [files, setFiles] = useState([]);
  const [error, setError] = useState('');
  const load = useCallback(() => {
    api.get('/api/salary-v2/bank-files').then(r => { setFiles(r.data.files || []); setError(''); }).catch(e => setError(words(e, 'Files nahi khuli')));
  }, []);
  useEffect(() => { load(); }, [load]);
  return (
    <div className="mx-auto max-w-5xl space-y-6 px-3 py-5 sm:px-6" data-testid="salary-bank-file-page">
      <header className="flex flex-wrap items-center gap-3">
        <Button variant="ghost" size="icon" onClick={() => navigate('/salary')} aria-label="Salary" data-testid="bank-file-back"><ArrowLeft className="h-5 w-5" /></Button>
        <div className="rounded-xl bg-gradient-to-br from-amber-500 to-orange-600 p-2.5"><Landmark className="h-5 w-5 text-white" /></div>
        <div className="min-w-0 flex-1">
          <h1 className="text-xl font-bold text-slate-900 sm:text-2xl" data-testid="bank-file-title">Bank file (Axis / SBI)</h1>
          <p className="text-xs text-slate-500 sm:text-sm">Checked, unpaid slips ki ek file. File me gayi slip &quot;wait&quot; par rehti hai, do baar pay nahi hoti.</p>
        </div>
      </header>
      <BankFileMake api={api} onMade={load} />
      {error && <p role="alert" className="text-sm text-rose-700" data-testid="bank-files-error">{error}</p>}
      <BankFileList api={api} files={files} onChanged={load} />
    </div>
  );
}
