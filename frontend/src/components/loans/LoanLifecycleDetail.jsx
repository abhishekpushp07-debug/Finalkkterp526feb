import React, { useCallback, useEffect, useState, useRef } from 'react';
import { ArrowLeft, Plus, CreditCard, Undo2, Percent, Lock, Pencil, RefreshCw } from 'lucide-react';
import { loanAPI } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { LoanAction, loanError, loanMoney, loanActionPermission } from './LoanAction';
import { LoanHistory } from './LoanHistory';
import { GlobalHistoryButton } from '../access/GlobalHistory';
import { EntryDocuments } from '../documents/EntryDocuments';
import { todayIST } from '../../utils/istDate';

export const LoanLifecycleDetail = ({ initialLoan, onBack }) => {
  const { hasPermission } = useAuth();
  const [loan, setLoan] = useState(initialLoan);
  const [asOf, setAsOf] = useState(todayIST());
  const [position, setPosition] = useState(null);
  const [action, setAction] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [revision, setRevision] = useState(0);
  const [schedulePage, setSchedulePage] = useState(1);
  const requestId = useRef(0);
  const canManage = hasPermission('loan_manage');
  const load = useCallback(async () => {
    if (!asOf) return;
    const current = ++requestId.current;
    setLoading(true); setError('');
    try { const [l, p] = await Promise.all([loanAPI.getLoanV2(initialLoan.id, { as_of: asOf }), loanAPI.position(initialLoan.id, { as_of: asOf })]); if (current === requestId.current) { setLoan(l.data); setPosition(p.data); } }
    catch (e) { if (current === requestId.current) { setPosition(null); setError(loanError(e)); } } finally { if (current === requestId.current) setLoading(false); }
  }, [initialLoan.id, asOf]);
  useEffect(() => { load(); }, [load, revision]);
  const saved = when => { setAsOf(when); setRevision(r => r + 1); };
  const stats = position?.stats || {};
  const metrics = [['principal-outstanding', 'Principal outstanding', stats.principal_outstanding], ['earned', 'Earned interest', stats.interest_accrued_total], ['paid', 'Net interest cash paid', stats.interest_paid_total], ['prepaid', 'Prepaid credit', stats.prepaid_interest], ['accrued-unpaid', 'Accrued unpaid', stats.interest_accrued_unpaid], ['due', 'Matured interest unpaid', stats.interest_due_unpaid]];
  const actions = [['drawdown', 'Drawdown', Plus], ['payment', 'Payment', CreditCard], ['refund', 'Refund', Undo2], ['rate', 'Rate change', Percent], ['override', 'Interest correction', Pencil], ['close', 'Close loan', Lock]];
  const rows = position?.schedule || [];
  return <div className="space-y-6 min-w-0" data-testid="loan-lifecycle-detail">
    <GlobalHistoryButton module="loans_v2" recordId={loan.id} testId="loan-effects-history" />
    <header className="flex gap-3 items-start"><Button size="icon" variant="outline" onClick={onBack} data-testid="loan-back" aria-label="Back to loans"><ArrowLeft size={18} /></Button><div className="min-w-0 flex-1"><h1 className="text-xl font-bold break-words" data-testid="loan-detail-title">{loan.loan_name}</h1><p className="text-sm text-slate-500 break-words" data-testid="loan-detail-terms">{loan.lender_display_name} · {stats.effective_interest_rate ?? loan.interest_rate}% p.a. · {loan.principal_basis === 'drawdowns' ? 'Drawdown basis' : 'Opening debt'} · {loan.status}{loan.closed_date ? ` ${loan.closed_date}` : ''}</p></div></header>
    <div className="flex items-end gap-2 flex-wrap"><label className="text-sm space-y-1">Position as of<Input type="date" value={asOf} onChange={e => { setAsOf(e.target.value); setSchedulePage(1); }} data-testid="loan-as-of" /></label><Button variant="outline" onClick={load} disabled={loading} data-testid="loan-reload"><RefreshCw size={15} className="mr-1" />Refresh</Button></div>
    {loading && <p className="text-sm" data-testid="loan-position-loading">Calculating position…</p>}
    {error && <p role="alert" data-testid="loan-position-error" className="text-red-700 break-words">{error}</p>}
    {position && <>
      <div className="grid grid-cols-2 lg:grid-cols-3 gap-x-4 gap-y-5 border-y py-5">{metrics.map(([id, name, value]) => <div key={id} className="min-w-0"><p className="text-xs text-slate-500">{name}</p><p className={`text-lg font-bold break-words ${id === 'prepaid' ? 'text-teal-700' : 'text-slate-800'}`} data-testid={`loan-${id}`}>{loanMoney(value)}</p></div>)}</div>
      {canManage && loan.status === 'active' && <div className="flex flex-wrap gap-2">{actions.map(([kind, title, Icon]) => <Button key={kind} variant="outline" size="sm" disabled={loading} data-testid={`loan-open-${kind}`} data-access-permission={loanActionPermission(kind)} onClick={() => setAction({ kind })}><Icon size={14} className="mr-1" />{title}</Button>)}</div>}
      <section className="space-y-3 min-w-0" data-testid="loan-interest-schedule"><div className="flex gap-2 flex-wrap items-center justify-between"><h2 className="text-lg font-bold">Interest periods</h2>{canManage && loan.status === 'active' && <Button size="sm" variant="ghost" data-testid="loan-extend-schedule" onClick={async () => { try { await loanAPI.refreshSchedule(loan.id); setRevision(r => r + 1); } catch (e) { setError(loanError(e)); } }}>Extend schedule</Button>}</div>
        <div className="divide-y border-y">{rows.slice((schedulePage - 1) * 12, schedulePage * 12).map(row => <div className="py-3 grid grid-cols-2 md:grid-cols-5 gap-2 text-sm" key={row.id} data-testid={`loan-period-${row.period_start_date}`}><div><p className="font-semibold">{row.period_start_date}</p><p className="text-xs text-slate-500">Due {row.due_date}</p></div><div><p className="text-xs text-slate-500">Period estimate / agreed</p><p data-testid={`loan-period-final-${row.id}`}>{loanMoney(row.interest_due_final)}</p></div><div><p className="text-xs text-slate-500">Earned</p><p data-testid={`loan-period-earned-${row.id}`}>{loanMoney(row.interest_accrued)}</p></div><div><p className="text-xs text-slate-500">Earned covered</p><p data-testid={`loan-period-covered-${row.id}`}>{loanMoney(row.interest_earned_covered)}</p></div><p className="text-xs self-center font-semibold" data-testid={`loan-period-status-${row.id}`}>{row.status}</p></div>)}</div>
        <div className="flex gap-3 items-center"><Button size="sm" variant="outline" disabled={schedulePage === 1} onClick={() => setSchedulePage(p => p - 1)} data-testid="loan-periods-previous">Previous</Button><span className="text-xs" data-testid="loan-periods-page">{schedulePage} / {Math.max(1, Math.ceil(rows.length / 12))}</span><Button size="sm" variant="outline" disabled={schedulePage * 12 >= rows.length} onClick={() => setSchedulePage(p => p + 1)} data-testid="loan-periods-next">Next</Button></div>
      </section>
      <EntryDocuments module="loans_v2" entityId={loan.id} title="Loan agreement & documents" />
      <LoanHistory loan={loan} revision={revision} canManage={canManage} onReverse={source => setAction({ kind: 'reverse', source })} onEdit={source => setAction({ kind: 'edit-payment', source })} />
      {action && <LoanAction key={action.kind} action={action} loan={loan} position={position} onClose={() => setAction(null)} onSaved={saved} />}
    </>}
  </div>;
};