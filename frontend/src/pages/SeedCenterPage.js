import React, { useState, useCallback } from 'react';
import { useAuth } from '../context/AuthContext';
import { toast } from 'sonner';
import { Play, RotateCcw, FileText, CheckCircle2, Loader2, Database, Users, Package, FileCheck, CreditCard, ArrowLeftRight, Receipt } from 'lucide-react';

const API = process.env.REACT_APP_BACKEND_URL;

export default function SeedCenterPage() {
  const { token } = useAuth();
  const [running, setRunning] = useState(false);
  const [rollingBack, setRollingBack] = useState(false);
  const [report, setReport] = useState(null);
  const [seedResult, setSeedResult] = useState(null);

  const authHeaders = { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` };

  const runSeed = useCallback(async () => {
    setRunning(true);
    setSeedResult(null);
    try {
      const res = await fetch(`${API}/api/seed/golden-v1/run`, { method: 'POST', headers: authHeaders });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Seed failed');
      setSeedResult(data);
      toast.success(`Golden Dataset v1 created in ${data.elapsed_ms}ms`);
    } catch (e) {
      toast.error(e.message);
    } finally {
      setRunning(false);
    }
  }, [token]);

  const rollback = useCallback(async () => {
    if (!window.confirm('Delete ALL Golden Dataset v1 data? This cannot be undone.')) return;
    setRollingBack(true);
    try {
      const res = await fetch(`${API}/api/seed/golden-v1/rollback`, { method: 'POST', headers: authHeaders });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Rollback failed');
      setSeedResult(null);
      setReport(null);
      toast.success(`Rolled back: ${Object.entries(data.deleted_counts || {}).map(([k,v]) => `${k}:${v}`).join(', ')}`);
    } catch (e) {
      toast.error(e.message);
    } finally {
      setRollingBack(false);
    }
  }, [token]);

  const viewReport = useCallback(async () => {
    try {
      const res = await fetch(`${API}/api/seed/golden-v1/report`, { headers: authHeaders });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Report fetch failed');
      setReport(data);
    } catch (e) {
      toast.error(e.message);
    }
  }, [token]);

  return (
    <div className="space-y-6" data-testid="seed-center-page">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-800" data-testid="seed-center-title">Seed Center</h1>
          <p className="text-sm text-slate-500 mt-1">Golden Dataset Wizard v1 — Deterministic regression data</p>
        </div>
        <span className="px-3 py-1 text-xs font-semibold rounded-full bg-amber-100 text-amber-700">STAGING ONLY</span>
      </div>

      {/* Action Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Run */}
        <button
          onClick={runSeed}
          disabled={running}
          data-testid="seed-run-btn"
          className="flex items-center gap-3 p-4 rounded-xl border-2 border-emerald-200 bg-emerald-50 hover:bg-emerald-100 transition-all disabled:opacity-50 text-left"
        >
          {running ? <Loader2 className="w-8 h-8 text-emerald-600 animate-spin" /> : <Play className="w-8 h-8 text-emerald-600" />}
          <div>
            <div className="font-semibold text-emerald-800">Create Golden Dataset</div>
            <div className="text-xs text-emerald-600">Idempotent — safe to re-run</div>
          </div>
        </button>

        {/* Report */}
        <button
          onClick={viewReport}
          data-testid="seed-report-btn"
          className="flex items-center gap-3 p-4 rounded-xl border-2 border-blue-200 bg-blue-50 hover:bg-blue-100 transition-all text-left"
        >
          <FileText className="w-8 h-8 text-blue-600" />
          <div>
            <div className="font-semibold text-blue-800">View Report</div>
            <div className="text-xs text-blue-600">Counts, verification, login info</div>
          </div>
        </button>

        {/* Rollback */}
        <button
          onClick={rollback}
          disabled={rollingBack}
          data-testid="seed-rollback-btn"
          className="flex items-center gap-3 p-4 rounded-xl border-2 border-red-200 bg-red-50 hover:bg-red-100 transition-all disabled:opacity-50 text-left"
        >
          {rollingBack ? <Loader2 className="w-8 h-8 text-red-600 animate-spin" /> : <RotateCcw className="w-8 h-8 text-red-600" />}
          <div>
            <div className="font-semibold text-red-800">Rollback</div>
            <div className="text-xs text-red-600">Delete all seeded data</div>
          </div>
        </button>
      </div>

      {/* Seed Result */}
      {seedResult && (
        <div className="rounded-xl border border-emerald-200 bg-white p-5 space-y-4" data-testid="seed-result">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-5 h-5 text-emerald-600" />
            <h2 className="font-semibold text-slate-800">Seed Complete — {seedResult.elapsed_ms}ms</h2>
          </div>

          {/* Summary Stats */}
          {seedResult.summary && (
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3">
              <StatCard icon={<Database className="w-4 h-4" />} label="Company" value={seedResult.summary.company} />
              <StatCard icon={<Users className="w-4 h-4" />} label="Core Parties" value={seedResult.summary.core_parties} />
              <StatCard icon={<Package className="w-4 h-4" />} label="Core Items" value={seedResult.summary.core_items} />
              <StatCard icon={<FileCheck className="w-4 h-4" />} label="Challans" value={seedResult.summary.challans} />
              <StatCard icon={<FileCheck className="w-4 h-4" />} label="Total Bills" value={seedResult.summary.total_bills} />
              <StatCard icon={<CreditCard className="w-4 h-4" />} label="Payments" value={seedResult.summary.payments} />
              <StatCard icon={<ArrowLeftRight className="w-4 h-4" />} label="Transfers" value={seedResult.summary.site_transfers} />
              <StatCard icon={<Receipt className="w-4 h-4" />} label="Other Expenses" value={seedResult.summary.other_expenses} />
              <StatCard icon={<Users className="w-4 h-4" />} label="Total Parties" value={seedResult.summary.total_parties} />
              <StatCard icon={<Package className="w-4 h-4" />} label="Total Items" value={seedResult.summary.total_items} />
            </div>
          )}

          {/* Login Info */}
          <div className="bg-slate-50 rounded-lg p-3 border border-slate-200">
            <h3 className="text-sm font-semibold text-slate-700 mb-2">Login Credentials</h3>
            <div className="flex gap-6 text-sm">
              <div><span className="text-slate-500">Company Code:</span> <code className="font-bold text-slate-800" data-testid="seed-company-code">{seedResult.summary?.company_code}</code></div>
              <div><span className="text-slate-500">Phone:</span> <code className="font-bold text-slate-800" data-testid="seed-phone">{seedResult.summary?.login_phone}</code></div>
            </div>
          </div>
        </div>
      )}

      {/* Report */}
      {report && (
        <div className="rounded-xl border border-blue-200 bg-white p-5 space-y-4" data-testid="seed-report-view">
          <h2 className="font-semibold text-slate-800 flex items-center gap-2">
            <FileText className="w-5 h-5 text-blue-600" />
            Golden Dataset Report
          </h2>

          {/* Counts */}
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-2">
            {Object.entries(report.counts || {}).map(([k, v]) => (
              <div key={k} className="bg-slate-50 rounded-lg px-3 py-2 border">
                <div className="text-xs text-slate-500">{k}</div>
                <div className="text-lg font-bold text-slate-800">{v}</div>
              </div>
            ))}
          </div>

          {/* Verification */}
          {report.verification && (
            <div className="space-y-2">
              <h3 className="text-sm font-semibold text-slate-700">Verification Checksums</h3>
              <div className="bg-slate-50 rounded-lg p-3 border text-sm font-mono space-y-1">
                <div>Total Bills Grand Total: <span className="font-bold">{report.verification.total_bills_grand_total?.toLocaleString()}</span></div>
                <div>Total Payments Amount: <span className="font-bold">{report.verification.total_payments_amount?.toLocaleString()}</span></div>
                {report.verification.supplier_1_ambuja && (
                  <div className="mt-2 pt-2 border-t border-slate-200">
                    <div className="font-semibold mb-1">Supplier-1 (Ambuja Cement Agency):</div>
                    <div className="pl-3 space-y-0.5">
                      <div>Opening (DR): {report.verification.supplier_1_ambuja.opening_balance_dr?.toLocaleString()}</div>
                      <div>Total Billed: {report.verification.supplier_1_ambuja.total_billed?.toLocaleString()}</div>
                      <div>Total Paid: {report.verification.supplier_1_ambuja.total_paid?.toLocaleString()}</div>
                      <div className="font-bold">Expected Due: {report.verification.supplier_1_ambuja.expected_due?.toLocaleString()}</div>
                    </div>
                  </div>
                )}
                {report.verification.other_expenses && (
                  <div className="mt-2 pt-2 border-t border-slate-200">
                    <div className="font-semibold mb-1">Other Expenses:</div>
                    <div className="pl-3 space-y-0.5">
                      <div>SITE_A1: {report.verification.other_expenses.count_site_a1} entries, Total: {report.verification.other_expenses.total_amount_site_a1?.toLocaleString()}</div>
                      <div>SITE_A2: {report.verification.other_expenses.count_site_a2} entries, Total: {report.verification.other_expenses.total_amount_site_a2?.toLocaleString()}</div>
                      <div className="font-bold">Grand Total: {report.verification.other_expenses.total_amount?.toLocaleString()} (expected: {report.verification.other_expenses.expected_total_updated?.toLocaleString()})</div>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Login Info */}
          <div className="bg-blue-50 rounded-lg p-3 border border-blue-200 text-sm">
            <span className="font-semibold">Login:</span> Code <code className="font-bold">{report.login_info?.company_code}</code> / Phone <code className="font-bold">{report.login_info?.phone}</code>
          </div>
        </div>
      )}

      {/* Dataset Flow Description */}
      <div className="rounded-xl border border-slate-200 bg-white p-5">
        <h2 className="font-semibold text-slate-800 mb-3">Golden Dataset v1 — Flow</h2>
        <div className="space-y-2 text-sm text-slate-600">
          {[
            { phase: 'A', desc: 'Company GOLDEN_A + Project + OFFICE + SITE_A1 (Civil) + SITE_A2 (Finishing)' },
            { phase: 'B', desc: '25 deterministic items (Cement, Steel, Electrical, Plumbing, etc.)' },
            { phase: 'C', desc: '19 parties: 10 Suppliers + 5 Staff + 3 Subcontractors + 1 Lender' },
            { phase: 'D', desc: '24 Supplier-Item mappings with default rates + GST' },
            { phase: 'E', desc: 'Opening stock: SITE_A1 (Cement 100, Steel 500), SITE_A2 (Bricks 2000, Wire 1000)' },
            { phase: 'F', desc: '5 Challans (chronological dates, different suppliers/sites)' },
            { phase: 'G', desc: 'Convert Challan-1 + Challan-3 into bills' },
            { phase: 'H', desc: '3 Direct Bills (TMT 16mm, Wire, Cement)' },
            { phase: 'I', desc: '4 Payments (partial 30K, 20K, 15K, full settlement 48.6K)' },
            { phase: 'J', desc: '2 Site-to-Site Transfers (A1->A2 Cement 20 bags, A2->A1 Bricks 200)' },
            { phase: 'K', desc: '12 Other Expenses (6 per site) + same-day test + update test' },
            { phase: 'L', desc: 'Bulk stress data: 500 extra parties + 2000 extra items' },
          ].map(p => (
            <div key={p.phase} className="flex gap-2">
              <span className="font-mono font-bold text-teal-600 w-6 shrink-0">{p.phase}</span>
              <span>{p.desc}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function StatCard({ icon, label, value }) {
  return (
    <div className="bg-slate-50 rounded-lg px-3 py-2 border flex items-center gap-2">
      <span className="text-slate-400">{icon}</span>
      <div>
        <div className="text-xs text-slate-500">{label}</div>
        <div className="text-base font-bold text-slate-800">{typeof value === 'number' ? value.toLocaleString() : value}</div>
      </div>
    </div>
  );
}
