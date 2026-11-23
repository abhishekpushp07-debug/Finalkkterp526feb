import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ChevronDown, ChevronRight, ExternalLink, Loader2, Package, Truck } from 'lucide-react';
import axios from '../../services/managedAxios';
import { formatCurrency, formatDate } from '../../services/api';

const api = axios.create({ baseURL: '' });
api.interceptors.request.use(c => { const t = localStorage.getItem('token'); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });

const qty = n => Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 3 });
const rate = n => `₹${Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 2 })}`;
const Busy = ({ text, testId }) => <p role="status" data-testid={testId} className="flex items-center gap-2 px-3 py-3 text-xs text-slate-500 m-0"><Loader2 size={14} className="animate-spin text-teal-600" />{text}</p>;

// Third level: every challan / bill behind one party + material line.
const Documents = ({ party, item, query, testId }) => {
  const navigate = useNavigate();
  const [state, setState] = useState({});
  useEffect(() => {
    let live = true;
    setState({});
    api.get('/api/wp-reports/party-purchases/documents', { params: { ...query, party_id: party.party_id, item: item.item, unit: item.unit } })
      .then(r => live && setState({ docs: r.data.documents || [] }))
      .catch(() => live && setState({ error: true }));
    return () => { live = false; };
  }, [party.party_id, item.item, item.unit, query]);
  if (state.error) return <p role="alert" data-testid={`${testId}-error`} className="px-3 py-3 text-xs text-rose-700 m-0">Challan / bill load nahi hue. Band karke dobara kholiye.</p>;
  if (!state.docs) return <Busy text="Challan / bill la rahe hain…" testId={`${testId}-loading`} />;
  return (
    <div className="overflow-x-auto" data-testid={testId}>
      <table className="w-full text-xs">
        <thead><tr className="text-left text-[10px] uppercase tracking-wider text-slate-500">
          {['Date', 'Challan / Bill', 'Site', 'Qty', 'Rate', 'Amount'].map((h, i) => <th key={h} className={`px-3 py-2 font-bold ${i > 2 ? 'text-right' : ''}`}>{h}</th>)}
        </tr></thead>
        <tbody>{state.docs.map(doc => (
          <tr key={`${doc.source}-${doc.source_id}`} className="border-t border-slate-100" data-testid={`party-purchase-doc-${doc.source_id}`}>
            <td className="px-3 py-2 whitespace-nowrap text-slate-600">{formatDate(doc.date)}</td>
            <td className="px-3 py-2">
              <span className="inline-flex items-center gap-1.5 whitespace-nowrap">
                <span className={`rounded px-1.5 py-0.5 text-[9px] font-extrabold uppercase ${doc.source === 'challan' ? 'bg-amber-100 text-amber-800' : 'bg-violet-100 text-violet-800'}`}>{doc.source}</span>
                <span className="font-semibold text-slate-800">{doc.doc_no || '—'}</span>
                {doc.source_id && <button type="button" aria-label={`Open ${doc.source} ${doc.doc_no}`} data-testid={`party-purchase-doc-open-${doc.source_id}`}
                  onClick={() => navigate(`/${doc.source}s/${doc.source_id}`)} className="p-1 rounded text-teal-700 hover:bg-teal-50 transition-colors"><ExternalLink size={13} /></button>}
              </span>
            </td>
            <td className="px-3 py-2 text-slate-600 whitespace-nowrap">{doc.site}</td>
            <td className="px-3 py-2 text-right tabular-nums text-slate-800 whitespace-nowrap">{qty(doc.qty)} {doc.unit}</td>
            <td className="px-3 py-2 text-right tabular-nums text-slate-600">{rate(doc.rate)}</td>
            <td className="px-3 py-2 text-right tabular-nums font-bold text-slate-900">{formatCurrency(doc.value)}</td>
          </tr>))}
        </tbody>
      </table>
    </div>
  );
};

// Second level: one material of the party — total, site names, then its challans / bills on tap.
const MaterialRow = ({ party, item, index, query }) => {
  const [open, setOpen] = useState(false);
  const id = `party-purchase-item-${party.party_id || 'none'}-${index}`;
  return (
    <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
      <button type="button" aria-expanded={open} data-testid={id} onClick={() => setOpen(v => !v)} className="w-full text-left px-3 py-2.5 hover:bg-slate-50 transition-colors">
        <span className="flex items-start justify-between gap-3">
          <span className="flex items-center gap-2 min-w-0">
            <Package size={14} className="shrink-0 text-slate-400" />
            <span className="text-xs font-bold text-slate-800 break-words">{item.item}</span>
            <span className="shrink-0 rounded bg-slate-100 px-1.5 py-0.5 text-[9px] text-slate-500">{item.unit}</span>
          </span>
          <span className="shrink-0 text-right">
            <span className="block text-xs font-extrabold text-slate-900 tabular-nums" data-testid={`${id}-value`}>{formatCurrency(item.value)}</span>
            <span className="block text-[10px] text-slate-500 tabular-nums" data-testid={`${id}-qty`}>{qty(item.qty)} {item.unit}</span>
          </span>
        </span>
        <span className="mt-2 flex flex-wrap items-center gap-1.5">
          {item.sites.map(site => <span key={site.site_id} data-testid={`${id}-site-${site.site_id}`} className="rounded-full bg-teal-50 border border-teal-100 px-2 py-0.5 text-[10px] font-semibold text-teal-800">
            {site.site}: {qty(site.qty)} {item.unit} · {formatCurrency(site.value)}</span>)}
          <span className="ml-auto inline-flex items-center gap-1 text-[10px] font-bold text-teal-700">{item.doc_count} challan / bill{open ? <ChevronDown size={12} /> : <ChevronRight size={12} />}</span>
        </span>
      </button>
      {open && <div className="border-t border-slate-100 bg-slate-50/60"><Documents party={party} item={item} query={query} testId={`${id}-docs`} /></div>}
    </div>
  );
};

// First level: the party with its total; tap to see its materials.
const PartyRow = ({ party, query }) => {
  const [open, setOpen] = useState(false);
  const id = `party-purchase-row-${party.party_id || 'none'}`;
  return (
    <div className="rounded-2xl border border-slate-200 bg-white shadow-sm overflow-hidden">
      <button type="button" aria-expanded={open} data-testid={id} onClick={() => setOpen(v => !v)} className="w-full text-left px-4 py-3 flex items-center justify-between gap-3 hover:bg-slate-50 transition-colors">
        <span className="flex items-center gap-3 min-w-0">
          <span className="w-9 h-9 shrink-0 rounded-xl flex items-center justify-center bg-teal-600"><Truck size={16} className="text-white" /></span>
          <span className="min-w-0">
            <span className="block text-sm font-extrabold text-slate-900 break-words" data-testid={`${id}-name`}>{party.party_name}</span>
            <span className="block text-[11px] text-slate-500">{party.item_count} material · {party.doc_count} challan / bill · {party.sites.join(', ')}</span>
          </span>
        </span>
        <span className="shrink-0 flex items-center gap-2">
          <span className="text-sm font-black text-teal-700 tabular-nums" data-testid={`party-purchase-total-${party.party_id || 'none'}`}>{formatCurrency(party.total_value)}</span>
          {open ? <ChevronDown size={16} className="text-slate-400" /> : <ChevronRight size={16} className="text-slate-400" />}
        </span>
      </button>
      {open && <div className="border-t border-slate-100 bg-slate-50 p-3 space-y-2" data-testid={`${id}-items`}>
        {party.items.map((item, index) => <MaterialRow key={`${item.item}|${item.unit}`} party={party} item={item} index={index} query={query} />)}
      </div>}
    </div>
  );
};

// Party-wise purchased material: totals first; tap a party for its materials and sites; tap a material for every challan / bill.
export const PartyPurchases = ({ siteIds = [], itemIds = [], dateFrom = '', dateTo = '' }) => {
  const sitesKey = siteIds.join(','), itemsKey = itemIds.join(',');
  const query = useMemo(() => ({ ...(sitesKey && { site_ids: sitesKey }), ...(dateFrom && { date_from: dateFrom }), ...(dateTo && { date_to: dateTo }) }), [sitesKey, dateFrom, dateTo]);
  const [data, setData] = useState(null);
  const [error, setError] = useState(false);
  useEffect(() => {
    let live = true;
    setData(null); setError(false);
    api.get('/api/wp-reports/party-purchases', { params: { ...query, ...(itemsKey && { item_ids: itemsKey }) } })
      .then(r => live && setData(r.data)).catch(() => live && setError(true));
    return () => { live = false; };
  }, [query, itemsKey]);

  return (
    <section data-testid="party-purchases" className="min-w-0">
      <div className="flex flex-wrap items-end justify-between gap-2 mb-3">
        <div className="min-w-0">
          <h3 className="text-sm font-black text-slate-900 m-0">Party-wise Purchased Material</h3>
          <p className="text-[11px] text-slate-500 m-0 mt-0.5">Party dabaiye: uska maal aur site. Maal dabaiye: har challan / bill.</p>
        </div>
        {data && <p className="text-xs text-slate-600 m-0" data-testid="party-purchases-summary">
          {data.party_count} party · {data.doc_count} challan / bill · <b className="text-teal-700" data-testid="party-purchases-total">{formatCurrency(data.total_value)}</b></p>}
      </div>
      {error ? <p role="alert" data-testid="party-purchases-error" className="rounded-xl border border-rose-200 bg-rose-50 px-3 py-3 text-xs text-rose-700 m-0">Kharida maal load nahi hua. Page dobara kholiye.</p>
        : !data ? <Busy text="Party-wise kharida maal la rahe hain…" testId="party-purchases-loading" />
        : !data.parties.length ? <p data-testid="party-purchases-empty" className="rounded-xl border border-slate-200 bg-white px-3 py-4 text-xs text-slate-500 m-0">Is filter me koi kharida maal nahi mila.</p>
        : <div className="space-y-2.5">{data.parties.map(party => <PartyRow key={party.party_id || 'none'} party={party} query={query} />)}</div>}
      {data?.basis && <p className="text-[10px] text-slate-400 mt-3 mb-0" data-testid="party-purchases-basis">{data.basis}</p>}
    </section>
  );
};
