import React, { useState, useEffect, useCallback, useMemo } from 'react';

const API = process.env.REACT_APP_BACKEND_URL;
const fmt = (v) => typeof v === 'number' ? v.toLocaleString('en-IN', {maximumFractionDigits:2}) : v;

const STATUS_COLORS = {
  due: { bg: '#fef2f2', text: '#dc2626', border: '#fecaca' },
  advance: { bg: '#f0fdf4', text: '#16a34a', border: '#bbf7d0' },
  settled: { bg: '#f8fafc', text: '#64748b', border: '#e2e8f0' },
};

const UniversalDrilldownModal = ({ kpi, onClose, token, period }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [expanded, setExpanded] = useState({});
  const [dateFrom, setDateFrom] = useState(period?.from || '');
  const [dateTo, setDateTo] = useState(period?.to || '');

  const drilldownType = kpi?.drilldown_type;
  const partyType = kpi?.drilldown_party_type || '';
  const sourceKey = kpi?.drilldown_source_key || '';

  const fetchData = useCallback(async () => {
    if (!drilldownType || !token) return;
    setLoading(true);
    try {
      let url = `${API}/api/simple-reports/kpi-drilldown?type=${drilldownType}`;
      if (dateFrom) url += `&date_from=${dateFrom}`;
      if (dateTo) url += `&date_to=${dateTo}`;
      if (partyType) url += `&party_type=${partyType}`;
      if (sourceKey) url += `&source_key=${sourceKey}`;
      const res = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
      const d = await res.json();
      setData(d);
      if (d.groups?.length <= 8) {
        const exp = {};
        d.groups.forEach(g => { exp[g.key] = true; });
        setExpanded(exp);
      }
    } catch (e) { console.error(e); }
    setLoading(false);
  }, [drilldownType, dateFrom, dateTo, partyType, sourceKey, token]);

  useEffect(() => { fetchData(); }, [fetchData]);

  const config = data?.config || {};
  const grandTotals = data?.grand_totals || [];
  const columns = data?.columns || [];
  const allGroups = data?.groups || [];

  const filteredGroups = useMemo(() => {
    if (!search.trim()) return allGroups;
    const q = search.toLowerCase();
    return allGroups.filter(g =>
      g.label?.toLowerCase().includes(q) ||
      g.rows?.some(r => Object.values(r).some(v => String(v).toLowerCase().includes(q)))
    );
  }, [allGroups, search]);

  const toggle = (key) => setExpanded(prev => ({ ...prev, [key]: !prev[key] }));

  const gradient = config.gradient || ['#1e293b', '#0f172a'];

  if (!kpi) return null;

  return (
    <div data-testid="universal-drilldown-overlay" style={{position:'fixed',inset:0,zIndex:9999,display:'flex',flexDirection:'column',justifyContent:'flex-end',background:'rgba(0,0,0,0.5)',animation:'fadeIn 0.2s ease'}}>
      <div data-testid="universal-drilldown-modal" style={{height:'94vh',background:'#f8fafc',borderRadius:'20px 20px 0 0',display:'flex',flexDirection:'column',overflow:'hidden',animation:'slideUp 0.3s ease'}}>

        {/* Header */}
        <div style={{background:`linear-gradient(135deg, ${gradient[0]}, ${gradient[1]})`,padding:'20px 24px 16px',color:'#fff',flexShrink:0}}>
          <div style={{display:'flex',justifyContent:'space-between',alignItems:'flex-start'}}>
            <div style={{flex:1}}>
              <p style={{fontSize:10,opacity:0.6,textTransform:'uppercase',letterSpacing:'0.12em',margin:'0 0 4px'}}>KPI #{kpi.no} — {kpi.group}</p>
              <h2 style={{fontSize:18,fontWeight:800,margin:0,lineHeight:1.2}}>{config.title || kpi.label}</h2>
              {data?.period && <p style={{fontSize:10,opacity:0.5,margin:'4px 0 0'}}>{data.period.from} → {data.period.to}</p>}
            </div>
            <button data-testid="drilldown-close-btn" onClick={onClose} style={{background:'rgba(255,255,255,0.15)',border:'none',color:'#fff',width:32,height:32,borderRadius:8,cursor:'pointer',fontSize:16,display:'flex',alignItems:'center',justifyContent:'center'}}>✕</button>
          </div>

          {/* Date Filters */}
          <div style={{display:'flex',gap:8,marginTop:12}}>
            <input data-testid="drilldown-date-from" type="date" value={dateFrom} onChange={e=>setDateFrom(e.target.value)} style={{flex:1,padding:'6px 10px',borderRadius:8,border:'1px solid rgba(255,255,255,0.2)',background:'rgba(255,255,255,0.1)',color:'#fff',fontSize:12}}/>
            <input data-testid="drilldown-date-to" type="date" value={dateTo} onChange={e=>setDateTo(e.target.value)} style={{flex:1,padding:'6px 10px',borderRadius:8,border:'1px solid rgba(255,255,255,0.2)',background:'rgba(255,255,255,0.1)',color:'#fff',fontSize:12}}/>
            <button data-testid="drilldown-apply-btn" onClick={fetchData} style={{padding:'6px 16px',borderRadius:8,border:'none',background:'rgba(255,255,255,0.2)',color:'#fff',fontSize:12,cursor:'pointer',fontWeight:600}}>Apply</button>
          </div>
        </div>

        {/* Grand Totals Banner */}
        {grandTotals.length > 0 && (
          <div data-testid="drilldown-grand-totals" style={{display:'flex',gap:1,background:'#1e293b',flexShrink:0}}>
            {grandTotals.map((gt, i) => (
              <div key={i} style={{flex:1,padding:'12px 16px',background:'#1e293b',textAlign:'center'}}>
                <p style={{fontSize:9,color:'rgba(255,255,255,0.5)',textTransform:'uppercase',letterSpacing:'0.1em',margin:'0 0 2px'}}>{gt.label}</p>
                <p style={{fontSize:18,fontWeight:900,color:'#fff',margin:0}}>{gt.type === 'currency' ? `₹${fmt(gt.value)}` : gt.value}</p>
              </div>
            ))}
          </div>
        )}

        {/* Search Bar */}
        {config.search_placeholder && (
          <div style={{padding:'10px 16px',background:'#fff',borderBottom:'1px solid #e2e8f0',flexShrink:0}}>
            <input data-testid="drilldown-search" type="text" value={search} onChange={e=>setSearch(e.target.value)} placeholder={config.search_placeholder}
              style={{width:'100%',padding:'8px 14px',borderRadius:10,border:'1px solid #e2e8f0',fontSize:13,background:'#f8fafc',outline:'none'}}/>
          </div>
        )}

        {/* Content */}
        <div style={{flex:1,overflow:'auto',padding:'0 0 20px'}}>
          {loading ? (
            <div style={{display:'flex',alignItems:'center',justifyContent:'center',height:200}}>
              <div style={{width:32,height:32,border:'3px solid #e2e8f0',borderTopColor:gradient[0],borderRadius:'50%',animation:'spin 0.8s linear infinite'}}/>
            </div>
          ) : filteredGroups.length === 0 ? (
            <div style={{textAlign:'center',padding:'60px 20px',color:'#94a3b8'}}>
              <p style={{fontSize:32,margin:'0 0 8px'}}>—</p>
              <p style={{fontSize:14}}>No data found for this period</p>
            </div>
          ) : (
            <>
              {/* Column Header */}
              {columns.length > 0 && (
                <div data-testid="drilldown-column-header" style={{display:'flex',padding:'10px 16px',background:'#f1f5f9',borderBottom:'1px solid #e2e8f0',position:'sticky',top:0,zIndex:10}}>
                  <div style={{width:36}}></div>
                  {columns.map((col, i) => (
                    <div key={i} style={{width:col.width || `${100/columns.length}%`,fontSize:10,fontWeight:700,color:'#64748b',textTransform:'uppercase',letterSpacing:'0.05em',textAlign:col.type === 'currency' || col.type === 'number' ? 'right' : 'left',padding:'0 6px'}}>
                      {col.label}
                    </div>
                  ))}
                </div>
              )}

              {/* Groups */}
              {filteredGroups.map((group, gi) => {
                const isExpanded = expanded[group.key];
                const sc = STATUS_COLORS[group.status] || STATUS_COLORS.settled;
                return (
                  <div key={gi} data-testid={`drilldown-group-${gi}`} style={{borderBottom:'1px solid #f1f5f9'}}>
                    {/* Group Header */}
                    <div onClick={() => toggle(group.key)} style={{display:'flex',alignItems:'center',padding:'12px 16px',cursor:'pointer',background:isExpanded ? '#fff' : '#fafafa',transition:'background 0.15s',gap:8}}>
                      <div style={{width:20,height:20,borderRadius:6,background:isExpanded ? gradient[0] : '#e2e8f0',color:isExpanded ? '#fff' : '#64748b',display:'flex',alignItems:'center',justifyContent:'center',fontSize:10,fontWeight:700,transition:'all 0.15s',flexShrink:0}}>
                        {isExpanded ? '−' : '+'}
                      </div>
                      <div style={{flex:1,minWidth:0}}>
                        <p style={{fontSize:13,fontWeight:700,color:'#1e293b',margin:0,overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap'}}>{group.label}</p>
                        {group.subtotals && (
                          <p style={{fontSize:11,color:'#64748b',margin:'2px 0 0'}}>
                            {Object.entries(group.subtotals).map(([k,v]) => `${k}: ${typeof v === 'number' ? fmt(v) : v}`).join(' · ')}
                          </p>
                        )}
                      </div>
                      {group.status_label && (
                        <span style={{padding:'3px 10px',borderRadius:6,fontSize:10,fontWeight:700,background:sc.bg,color:sc.text,border:`1px solid ${sc.border}`,letterSpacing:'0.05em',flexShrink:0}}>
                          {group.status_label}
                        </span>
                      )}
                    </div>

                    {/* Expanded Rows */}
                    {isExpanded && group.rows && (
                      <div style={{background:'#fff',borderTop:'1px solid #f1f5f9'}}>
                        {group.rows.map((row, ri) => (
                          <div key={ri} data-testid={`drilldown-row-${gi}-${ri}`} style={{display:'flex',padding:'8px 16px',borderBottom:'1px solid #f8fafc',transition:'background 0.1s',alignItems:'center'}}>
                            <div style={{width:36}}></div>
                            {columns.map((col, ci) => (
                              <div key={ci} style={{width:col.width || `${100/columns.length}%`,fontSize:12,color:col.type === 'currency' ? '#1e293b' : '#475569',fontWeight:col.type === 'currency' ? 600 : 400,textAlign:col.type === 'currency' || col.type === 'number' ? 'right' : 'left',padding:'0 6px',overflow:'hidden',textOverflow:'ellipsis',whiteSpace:'nowrap'}}>
                                {col.type === 'currency' && typeof row[col.key] === 'number' ? `₹${fmt(row[col.key])}` :
                                 col.type === 'status' ? (
                                   <span style={{padding:'2px 8px',borderRadius:4,fontSize:10,fontWeight:700,
                                     background: row[col.key] === 'OVERDUE' || row[col.key] === 'DUE' || row[col.key] === 'CRITICAL' || row[col.key] === 'IMMINENT' ? '#fef2f2' :
                                                 row[col.key] === 'ADVANCE' || row[col.key] === 'SAFE' || row[col.key] === 'RECEIVED' || row[col.key] === 'PROFIT' ? '#f0fdf4' :
                                                 row[col.key] === 'AGING' || row[col.key] === 'MATURING' || row[col.key] === 'PARTIAL' || row[col.key] === 'EXPIRING' ? '#fffbeb' : '#f8fafc',
                                     color: row[col.key] === 'OVERDUE' || row[col.key] === 'DUE' || row[col.key] === 'CRITICAL' || row[col.key] === 'IMMINENT' ? '#dc2626' :
                                            row[col.key] === 'ADVANCE' || row[col.key] === 'SAFE' || row[col.key] === 'RECEIVED' || row[col.key] === 'PROFIT' ? '#16a34a' :
                                            row[col.key] === 'AGING' || row[col.key] === 'MATURING' || row[col.key] === 'PARTIAL' || row[col.key] === 'EXPIRING' ? '#d97706' : '#64748b',
                                   }}>{row[col.key]}</span>
                                 ) : String(row[col.key] ?? '')}
                              </div>
                            ))}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}

              {/* Summary Footer */}
              <div style={{padding:'16px',textAlign:'center',color:'#94a3b8',fontSize:11}}>
                {filteredGroups.length} group{filteredGroups.length !== 1 ? 's' : ''} · {filteredGroups.reduce((s,g) => s + (g.rows?.length || 0), 0)} rows
              </div>
            </>
          )}
        </div>
      </div>

      <style>{`
        @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
        @keyframes slideUp { from { transform: translateY(100%); } to { transform: translateY(0); } }
        @keyframes spin { to { transform: rotate(360deg); } }
      `}</style>
    </div>
  );
};

export default UniversalDrilldownModal;
