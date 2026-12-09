import React, { useState, useEffect } from 'react';
import axios from '../services/managedAxios';
import { Loader2, RefreshCw, Check, Clock, XCircle, TrendingUp } from 'lucide-react';
import { C } from '../components/CeoLayout';
import { SpeedSwitchCard } from './CeoSpeedSwitch';

const API = '';
const api = axios.create({ baseURL: API });
api.interceptors.request.use(c => { const t=localStorage.getItem('token'); if(t) c.headers.Authorization=`Bearer ${t}`; return c; });

const STATE_COLORS = {
  shadow: { bg: 'rgba(255,159,10,0.12)', color: '#ff9f0a', label: 'Shadow' },
  on:     { bg: 'rgba(48,209,88,0.12)', color: '#30d158', label: 'Live' },
  off:    { bg: 'rgba(255,255,255,0.08)', color: C.textMuted, label: 'Off' },
  ENABLED: { bg: 'rgba(48,209,88,0.12)', color: '#30d158', label: 'Enabled' },
  DISABLED: { bg: 'rgba(255,255,255,0.08)', color: C.textMuted, label: 'Disabled' },
};

const StatCard = ({ label, value, sub, color }) => (
  <div style={{ background: C.bgCard, borderRadius: 10, padding: '14px 16px',
    border: `1px solid ${C.border}`, minWidth: 120 }}>
    <p style={{ fontSize: 9, fontWeight: 700, color: C.label, margin: '0 0 4px',
      textTransform: 'uppercase', letterSpacing: '0.1em' }}>{label}</p>
    <p style={{ fontSize: 24, fontWeight: 900, color: color || C.text, margin: 0 }}>{value}</p>
    {sub && <p style={{ fontSize: 10, color: C.textMuted, margin: '2px 0 0' }}>{sub}</p>}
  </div>
);

const ReportMigrationPage = () => {
  const [shadowMetrics, setShadowMetrics] = useState(null);
  const [flags, setFlags] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadData = async () => {
    setLoading(true);
    try {
      const [m, f] = await Promise.all([
        api.get('/api/ceo/reports/shadow-metrics'),
        api.get('/api/ceo/reports/feature-flags'),
      ]);
      setShadowMetrics(m.data);
      setFlags(f.data);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  };

  useEffect(() => { loadData(); }, []);

  const reportFlags = Object.entries(flags?.all_flags || {})
    .filter(([k]) => k.startsWith('RPT_'))
    .map(([flag, info]) => ({ flag, ...info }));

  const shadowReports = reportFlags.filter(f => f.state === 'shadow');
  const liveReports = reportFlags.filter(f => f.state === 'on');
  const offReports = reportFlags.filter(f => f.state === 'off');

  const summary = shadowMetrics?.summary || {};
  const byReport = shadowMetrics?.by_report || {};

  return (
    <div data-testid="ceo-report-migration-page" style={{ fontFamily: "'Manrope','Inter',sans-serif" }}>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 20 }}>
        <div>
          <h1 style={{ fontSize: 24, fontWeight: 900, color: C.text, margin: 0 }}>Report Migration Monitor</h1>
          <p style={{ fontSize: 11, color: C.textMuted, margin: '2px 0 0' }}>
            Phase R3: MongoDB Aggregation Pipeline Migration
          </p>
        </div>
        <button onClick={loadData} disabled={loading}
          style={{ display: 'flex', alignItems: 'center', gap: 6, padding: '8px 14px',
            borderRadius: 8, border: `1px solid ${C.border}`, background: 'transparent',
            fontSize: 11, fontWeight: 600, color: C.textSub, cursor: 'pointer' }}>
          <RefreshCw style={{ width: 12, height: 12, animation: loading ? 'spin 1s linear infinite' : undefined }}/>
          Refresh
        </button>
      </div>

      <SpeedSwitchCard />

      {loading ? (
        <div style={{ display: 'flex', justifyContent: 'center', padding: 60 }}>
          <Loader2 style={{ width: 24, height: 24, color: C.blue, animation: 'spin 1s linear infinite' }}/>
        </div>
      ) : (
        <>
          {/* Stats */}
          <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginBottom: 24 }}>
            <StatCard label="Total Reports" value={reportFlags.length} sub="RPT_* flags"/>
            <StatCard label="In Shadow" value={shadowReports.length} color="#ff9f0a" sub="Testing in background"/>
            <StatCard label="Live (on)" value={liveReports.length} color="#30d158" sub="Using new pipeline"/>
            <StatCard label="Off" value={offReports.length} sub="Using old Python"/>
            <StatCard label="Shadow Runs" value={summary.total_runs || 0} sub="Total comparisons"/>
            <StatCard label="Match Rate" value={summary.overall_match_rate || '0%'} color={summary.total_mismatches > 0 ? '#ff3b30' : '#30d158'}/>
            <StatCard label="Gate Ready" value={summary.reports_gate_ready || 0} color="#30d158" sub="100+ runs, 0 diff"/>
          </div>

          {/* Migration Protocol */}
          <div style={{ background: C.bgCard, borderRadius: 12, padding: '16px 20px', border: `1px solid ${C.border}`, marginBottom: 24 }}>
            <p style={{ fontSize: 11, fontWeight: 700, color: C.label, margin: '0 0 10px', textTransform: 'uppercase' }}>
              Migration Protocol (Zero-Risk)
            </p>
            <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <div style={{ width: 24, height: 24, borderRadius: 6, background: 'rgba(255,255,255,0.08)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <span style={{ fontSize: 11, fontWeight: 800, color: C.textMuted }}>1</span>
                </div>
                <span style={{ fontSize: 11, color: C.textSub }}>Create pipeline → <strong style={{ color: '#ff9f0a' }}>shadow</strong></span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <div style={{ width: 24, height: 24, borderRadius: 6, background: 'rgba(255,159,10,0.15)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <span style={{ fontSize: 11, fontWeight: 800, color: '#ff9f0a' }}>2</span>
                </div>
                <span style={{ fontSize: 11, color: C.textSub }}>Run 100+ times, 0 diff → <strong style={{ color: '#30d158' }}>gate passed</strong></span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <div style={{ width: 24, height: 24, borderRadius: 6, background: 'rgba(48,209,88,0.15)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <span style={{ fontSize: 11, fontWeight: 800, color: '#30d158' }}>3</span>
                </div>
                <span style={{ fontSize: 11, color: C.textSub }}>Enable <strong style={{ color: '#30d158' }}>on</strong> → Live migration</span>
              </div>
            </div>
          </div>

          {/* Shadow Reports Table */}
          <div style={{ background: C.bgCard, borderRadius: 12, border: `1px solid ${C.border}`, overflow: 'hidden' }}>
            <div style={{ padding: '14px 20px', borderBottom: `1px solid ${C.divider}` }}>
              <p style={{ fontSize: 13, fontWeight: 800, color: C.text, margin: 0 }}>Report Flags Status</p>
            </div>
            <div style={{ maxHeight: 400, overflowY: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                <thead>
                  <tr style={{ background: 'rgba(255,255,255,0.02)' }}>
                    <th style={{ padding: '10px 16px', textAlign: 'left', fontSize: 9, fontWeight: 700, color: C.label, textTransform: 'uppercase' }}>Report</th>
                    <th style={{ padding: '10px 16px', textAlign: 'center', fontSize: 9, fontWeight: 700, color: C.label, textTransform: 'uppercase' }}>State</th>
                    <th style={{ padding: '10px 16px', textAlign: 'right', fontSize: 9, fontWeight: 700, color: C.label, textTransform: 'uppercase' }}>Runs</th>
                    <th style={{ padding: '10px 16px', textAlign: 'right', fontSize: 9, fontWeight: 700, color: C.label, textTransform: 'uppercase' }}>Matches</th>
                    <th style={{ padding: '10px 16px', textAlign: 'right', fontSize: 9, fontWeight: 700, color: C.label, textTransform: 'uppercase' }}>Diffs</th>
                    <th style={{ padding: '10px 16px', textAlign: 'center', fontSize: 9, fontWeight: 700, color: C.label, textTransform: 'uppercase' }}>Gate</th>
                  </tr>
                </thead>
                <tbody>
                  {reportFlags.map(f => {
                    const rptId = f.flag.replace('_MODE', '').replace('RPT_', 'RPT-');
                    const metrics = byReport[rptId] || {};
                    const st = STATE_COLORS[f.state] || STATE_COLORS.off;
                    const gateReady = metrics.gate_ready;
                    
                    return (
                      <tr key={f.flag} style={{ borderBottom: `1px solid ${C.divider}` }}>
                        <td style={{ padding: '10px 16px' }}>
                          <p style={{ fontSize: 11, fontWeight: 600, color: C.text, margin: 0 }}>{f.flag.replace('RPT_', '').replace('_MODE', '')}</p>
                          <p style={{ fontSize: 9, color: C.textMuted, margin: '2px 0 0' }}>{f.description?.slice(0, 50)}</p>
                        </td>
                        <td style={{ padding: '10px 16px', textAlign: 'center' }}>
                          <span style={{ fontSize: 9, fontWeight: 700, padding: '3px 10px', borderRadius: 10,
                            background: st.bg, color: st.color, textTransform: 'uppercase' }}>{st.label}</span>
                        </td>
                        <td style={{ padding: '10px 16px', textAlign: 'right', fontSize: 12, fontWeight: 600, color: C.text }}>
                          {metrics.runs || 0}
                        </td>
                        <td style={{ padding: '10px 16px', textAlign: 'right', fontSize: 12, fontWeight: 600, color: '#30d158' }}>
                          {metrics.matches || 0}
                        </td>
                        <td style={{ padding: '10px 16px', textAlign: 'right', fontSize: 12, fontWeight: 600,
                          color: (metrics.mismatches || 0) > 0 ? '#ff3b30' : C.textMuted }}>
                          {metrics.mismatches || 0}
                        </td>
                        <td style={{ padding: '10px 16px', textAlign: 'center' }}>
                          {gateReady ? (
                            <Check style={{ width: 16, height: 16, color: '#30d158' }}/>
                          ) : f.state === 'on' ? (
                            <TrendingUp style={{ width: 16, height: 16, color: '#30d158' }}/>
                          ) : f.state === 'shadow' ? (
                            <Clock style={{ width: 16, height: 16, color: '#ff9f0a' }}/>
                          ) : (
                            <XCircle style={{ width: 14, height: 14, color: C.textMuted }}/>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}

      <style>{`@keyframes spin{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}`}</style>
    </div>
  );
};

export default ReportMigrationPage;
