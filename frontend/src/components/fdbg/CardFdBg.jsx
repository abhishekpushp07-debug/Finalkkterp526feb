import React, { useEffect, useState } from 'react';
import { Landmark, ChevronRight, X, FileSpreadsheet, FileText } from 'lucide-react';
import { toast } from 'sonner';
import axios from '../../services/managedAxios';
import { formatDate } from '../../services/api';
import { formatReportMoney as formatCurrency } from '../../services/reportMoney';
import { exportScreenExcel, money } from '../../utils/screenExcel';
import { PrintSheet } from '../print/PrintSheet';
import { ScopedControl } from '../access/ScopedControl';
import { HAAL_TONE, haalText } from './Haal';
import { useDrillPage } from '../../hooks/useDrillPage';
import { DrillBack, DrillStyleSwitch, drillPageProps } from '../DrillPageParts';

const LOCAL = { action: 'local' };
const NOTE = 'Sirf jaankari: kisi total, Status ya profit me nahi judta';

// Running FD / BG of the cards on screen, as they stand today. Read apart from the card, so the card opens as fast as before.
export const useCardFdBg = (siteIds, allowed) => {
  const [info, setInfo] = useState(null);
  const key = (siteIds || []).join(',');
  useEffect(() => {
    if (!allowed) { setInfo(null); return undefined; }
    let alive = true;
    axios.get('/api/fd-bg/card-blocks', { params: key ? { site_id: key } : {} })
      .then(r => { if (alive) setInfo(r.data); }).catch(() => { if (alive) setInfo(null); });
    return () => { alive = false; };
  }, [key, allowed]);
  return info;
};

const pair = v => `FD ${v.fd} · BG ${v.bg}`;
const hasAny = block => !!block && block.fd.count + block.bg.count > 0;
const daysText = h => (h.days === null ? '-' : h.days < 0 ? `${-h.days} din pehle nikli` : h.days === 0 ? 'Aaj' : `${h.days} din`);
const fdAmount = f => (f.funding_basis === 'record_only' ? f.principal_amount : f.principal_remaining ?? f.principal_amount);

// The lines of one card's block, in the order the card shows them (the same list feeds the card, its Excel and its PDF).
export const fdBgLines = (block, days = 30) => [
  { key: 'fd', label: 'Chalu FD', value: `${block.fd.count} · ${formatCurrency(block.fd.amount)}`,
    sub: [block.fd.held === null ? 'Roki / khuli: is login ko nahi dikhti' : `Roki ${formatCurrency(block.fd.held)} · Khuli ${formatCurrency(block.fd.free)}`,
      block.fd.record_only ? `${block.fd.record_only} sirf record: rakam jod me nahi` : ''].filter(Boolean) },
  { key: 'bg', label: 'Chalu BG', value: `${block.bg.count} · ${formatCurrency(block.bg.amount)}` },
  { key: 'to-be-broken', label: 'To be broken', value: pair(block.to_be_broken), tone: block.to_be_broken.fd + block.to_be_broken.bg ? '#b45309' : undefined },
  { key: 'soon', label: `Agle ${days} din me poori / khatm`, value: pair(block.soon) },
  ...(block.overdue.fd + block.overdue.bg ? [{ key: 'overdue', label: 'Tareekh nikal chuki', value: pair(block.overdue), tone: '#b91c1c' }] : []),
];

// Excel rows of the block for every card on screen: company first, then each site that has a FD / BG.
export const fdBgSheet = (info, companyLabel, siteCards) => {
  const row = (name, b) => [name, b.fd.count, money(b.fd.amount), b.fd.held === null ? '' : money(b.fd.held), b.fd.free === null ? '' : money(b.fd.free), b.fd.record_only,
    b.bg.count, money(b.bg.amount), b.to_be_broken.fd, b.to_be_broken.bg, b.soon.fd, b.soon.bg, b.overdue.fd, b.overdue.bg];
  return { name: 'FD BG (sirf jaankari)', rows: [
    ['FD / BG (sirf jaankari)', `Aaj ki sthiti · ${info.as_of}`], [NOTE], [],
    ['Card', 'Chalu FD', 'Chalu FD rakam', 'Roki (BG ke peeche)', 'Khuli', 'Sirf record FD (rakam jod me nahi)', 'Chalu BG', 'Chalu BG rakam',
      'To be broken FD', 'To be broken BG', `Agle ${info.soon_days} din FD`, `Agle ${info.soon_days} din BG`, 'Tareekh nikal chuki FD', 'Tareekh nikal chuki BG'],
    row(companyLabel, info.company),
    ...siteCards.filter(s => info.sites[s.site_id]).map(s => row(s.site_name, info.sites[s.site_id])),
  ] };
};

// The dashed "information only" block on a Current Status card. Tapping it opens the FD / BG behind it.
export const CardFdBgBlock = ({ info, siteId = null, onOpen, testId }) => {
  const block = info && (siteId ? info.sites[siteId] : info.company);
  if (!hasAny(block)) return null;
  return (
    <ScopedControl as="button" policy={LOCAL} type="button" onClick={onOpen} data-testid={testId} data-print-keep=""
      className="mt-3 ml-2.5 block w-[calc(100%-10px)] min-w-0 rounded-xl border border-dashed border-slate-400 bg-slate-50 px-3 py-2.5 text-left transition-colors duration-150 hover:bg-slate-100">
      <span className="mb-2 flex flex-wrap items-center gap-x-2 gap-y-1">
        <Landmark className="h-3 w-3 shrink-0 text-slate-500" />
        <span className="text-[9px] font-extrabold uppercase tracking-widest text-slate-600">FD / BG</span>
        <span className="rounded border border-slate-300 bg-white px-1.5 py-0.5 text-[8px] font-extrabold uppercase tracking-wider text-slate-500" data-testid={`${testId}-info-tag`}>Sirf jaankari</span>
        <span className="text-[9px] font-semibold text-slate-500" data-testid={`${testId}-as-of`}>Aaj ki sthiti · {formatDate(info.as_of)}</span>
        <ChevronRight className="ml-auto h-3 w-3 shrink-0 text-slate-400" />
      </span>
      <span className="grid min-w-0 grid-cols-2 gap-x-3 gap-y-2 sm:grid-cols-4">
        {fdBgLines(block, info.soon_days).map(line => (
          <span key={line.key} className="block min-w-0">
            <span className="block text-[9px] font-semibold uppercase tracking-wider text-slate-500" style={{ overflowWrap: 'anywhere' }}>{line.label}</span>
            <span className="block text-xs font-extrabold" style={{ color: line.tone || '#1e293b', overflowWrap: 'anywhere' }} data-testid={`${testId}-${line.key}`}>{line.value}</span>
            {line.sub?.map((text, i) => <span key={text} className="block text-[10px] text-slate-500" style={{ overflowWrap: 'anywhere' }} data-testid={`${testId}-${line.key}-sub-${i}`}>{text}</span>)}
          </span>
        ))}
      </span>
    </ScopedControl>
  );
};

// paper = the PDF page: the table must fit A4 width, so cells are tighter and the screen's side-scroll width is dropped.
const cells = paper => {
  const td = `${paper ? 'px-1.5 py-1.5 text-[9px]' : 'px-3 py-2 text-xs'} align-top text-slate-800`;
  return { td, num: `${td} whitespace-nowrap text-right font-mono font-bold`,
    th: `${paper ? 'px-1.5 py-1.5 text-[8px]' : 'whitespace-nowrap px-3 py-2 text-[9px]'} border-b-2 border-slate-200 bg-slate-50 text-left font-extrabold uppercase tracking-wider text-slate-500` };
};

const Chip = ({ h, paper }) => <span className={`inline-block rounded-full border font-bold ${paper ? 'px-1.5 py-0.5 text-[8px]' : 'whitespace-nowrap px-2 py-0.5 text-[10px]'} ${HAAL_TONE[h.state]}`}>{haalText(h)}</span>;

const COLUMNS = {
  fd: [
    ['FD No', f => f.fd_number, 'tight'], ['Site', f => f.site_name, 'wide'], ['Bank', f => f.bank_name || '-', 'wide'],
    ['Rakam', f => fdAmount(f), 'money', f => (f.funding_basis === 'record_only' ? 'Sirf record' : '')],
    ['Roki', f => f.haal.held, 'money'], ['Khuli', f => f.haal.free, 'money'],
    ['Shuru', f => f.start_date, 'date'], ['Maturity', f => f.maturity_date, 'date'], ['Din baaki', f => daysText(f.haal), 'tight'],
    ['Haal', f => haalText(f.haal), 'chip'], ['Judi BG', f => (f.active_bg_numbers?.length ? f.active_bg_numbers.join(', ') : 'Koi BG nahi'), 'wide'],
  ],
  bg: [
    ['BG No', b => b.bg_number, 'tight'], ['Site', b => b.site_name, 'wide'], ['Bank', b => b.bank_name || '-', 'wide'], ['Rakam', b => b.bg_amount, 'money'],
    ['Shuru', b => b.issue_date, 'date'], ['Expiry', b => b.expiry_date, 'date'], ['Din baaki', b => daysText(b.haal), 'tight'],
    ['Haal', b => haalText(b.haal), 'chip'], ['Judi FD', b => (b.linked_fd_id ? b.linked_fd_number || 'FD' : 'FD nahi: seedhi'), 'wide'],
  ],
};
const TOTALS = {
  fd: block => ({ Rakam: block.fd.amount, Roki: block.fd.held, Khuli: block.fd.free }),
  bg: block => ({ Rakam: block.bg.amount }),
};

const Table = ({ kind, rows, block, testId, paper = false }) => {
  const { td: TD, num: NUM, th: TH } = cells(paper);
  const totals = TOTALS[kind](block);
  const count = block[kind].count;
  return (
    <div className="min-w-0" data-testid={`${testId}-${kind}`}>
      <p className="mb-1.5 text-[11px] font-extrabold uppercase tracking-wider text-slate-700" data-print-head="">Chalu {kind.toUpperCase()} · <span data-testid={`${testId}-${kind}-count`}>{count}</span></p>
      {rows.length === 0 ? <p className="rounded-lg border border-slate-200 bg-white px-3 py-3 text-xs text-slate-500">Koi chalu {kind.toUpperCase()} nahi</p> : (
        <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
          <table className="w-full border-collapse" style={paper ? undefined : { minWidth: kind === 'fd' ? 1100 : 900 }}>
            <thead><tr>{COLUMNS[kind].map(([label, , type]) => <th key={label} className={`${TH} ${type === 'money' ? 'text-right' : ''}`}>{label}</th>)}</tr></thead>
            <tbody>
              {rows.map(r => (
                <tr key={r.id} className="border-b border-slate-100" data-testid={`${testId}-${kind}-row-${r.id}`}>
                  {COLUMNS[kind].map(([label, pick, type, note]) => {
                    const v = pick(r);
                    if (type === 'money') return <td key={label} className={NUM}>{v === null || v === undefined ? '-' : formatCurrency(v)}{note?.(r) && <span className="block font-sans text-[10px] font-normal text-slate-500">{note(r)}</span>}</td>;
                    if (type === 'chip') return <td key={label} className={TD}><Chip h={r.haal} paper={paper} /></td>;
                    return <td key={label} className={`${TD} ${!paper && (type === 'date' || type === 'tight') ? 'whitespace-nowrap' : ''}`} style={paper ? { overflowWrap: 'anywhere' } : type === 'wide' ? { minWidth: 120 } : undefined}>{type === 'date' ? formatDate(v) : v}</td>;
                  })}
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr className="bg-slate-100">
                {COLUMNS[kind].map(([label, , type], i) => (
                  <td key={label} className={type === 'money' ? NUM : `${TD} font-extrabold`} data-testid={type === 'money' ? `${testId}-${kind}-total-${label.toLowerCase()}` : undefined}>
                    {i === 0 ? 'Jod' : type === 'money' ? (totals[label] === null ? '-' : formatCurrency(totals[label])) : ''}
                  </td>
                ))}
              </tr>
            </tfoot>
          </table>
        </div>
      )}
      {kind === 'fd' && block.fd.record_only > 0 && <p className="mt-1 text-[10px] text-slate-500">{block.fd.record_only} FD sirf record hai: ginti me hai, rakam ke jod me nahi.</p>}
    </div>
  );
};

const cell = (r, [, pick, type]) => { const v = pick(r); return type === 'money' ? (v === null || v === undefined ? '' : money(v)) : v ?? ''; };

// The FD / BG behind one card's block: every running record of that card, nearest date first, with Excel and PDF.
export const CardFdBgList = ({ info, siteId = null, title, onClose }) => {
  const [printing, setPrinting] = useState(false);
  const block = siteId ? info.sites[siteId] : info.company;
  const rows = { fd: info.fds.filter(f => !siteId || f.site_id === siteId), bg: info.bgs.filter(b => !siteId || b.site_id === siteId) };
  const fileName = `FD_BG_${title}_${info.as_of}`;
  const page = useDrillPage('status', onClose);

  useEffect(() => {
    const onKey = e => { if (e.key === 'Escape' && !printing) { e.stopPropagation(); onClose(); } };
    window.addEventListener('keydown', onKey, true);
    return () => window.removeEventListener('keydown', onKey, true);
  }, [onClose, printing]);

  const excel = async () => {
    const sheet = kind => ({ name: `Chalu ${kind.toUpperCase()}`, rows: [COLUMNS[kind].map(([label]) => label), ...rows[kind].map(r => COLUMNS[kind].map(col => cell(r, col))),
      COLUMNS[kind].map(([label, , type], i) => (i === 0 ? 'Jod' : type === 'money' && TOTALS[kind](block)[label] !== null ? money(TOTALS[kind](block)[label]) : ''))] });
    try {
      await exportScreenExcel(fileName, [
        { name: 'FD BG', rows: [['FD / BG (sirf jaankari)', title], ['Aaj ki sthiti', info.as_of], [NOTE], [], ...fdBgLines(block, info.soon_days).map(l => [l.label, l.value, ...(l.sub || [])])] },
        sheet('fd'), sheet('bg')]);
      toast.success('Excel download ho gayi');
    } catch { toast.error('Excel nahi bani. Dobara dabaiye.'); }
  };

  const body = paper => (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-x-3 gap-y-2 rounded-xl border border-dashed border-slate-400 bg-white px-3 py-2.5 sm:grid-cols-4" data-testid={paper ? 'card-fdbg-paper-summary' : 'card-fdbg-list-summary'}>
        {fdBgLines(block, info.soon_days).map(line => (
          <div key={line.key} className="min-w-0">
            <p className="text-[9px] font-semibold uppercase tracking-wider text-slate-500">{line.label}</p>
            <p className="text-xs font-extrabold" style={{ color: line.tone || '#1e293b' }} data-testid={`card-fdbg-${paper ? 'paper' : 'list'}-${line.key}`}>{line.value}</p>
            {line.sub?.map(text => <p key={text} className="text-[10px] text-slate-500">{text}</p>)}
          </div>
        ))}
      </div>
      <Table kind="fd" rows={rows.fd} block={block} paper={paper} testId={paper ? 'card-fdbg-paper' : 'card-fdbg-list'} />
      <Table kind="bg" rows={rows.bg} block={block} paper={paper} testId={paper ? 'card-fdbg-paper' : 'card-fdbg-list'} />
      <p className="text-[10px] text-slate-500">Yahan sirf chalu FD / BG hain. Band ho chuki FD / BG aur unka poora hisaab FD aur BG ki apni screen par hai.</p>
    </div>
  );

  return (
    <div style={{ position: 'fixed', inset: 0, zIndex: 10002, background: 'rgba(15,23,42,0.55)', backdropFilter: 'blur(4px)', display: 'flex', alignItems: 'flex-end' }} onClick={onClose}>
      <div role="dialog" aria-modal="true" aria-label={`FD / BG · ${title}`} onClick={e => e.stopPropagation()} data-testid="card-fdbg-list" {...drillPageProps(page)}
        style={{ width: '100%', maxWidth: 980, margin: '0 auto', maxHeight: '90vh', background: '#f8fafc', borderRadius: '24px 24px 0 0', display: 'flex', flexDirection: 'column', overflow: 'hidden', boxShadow: '0 -8px 48px rgba(0,0,0,0.2)' }}>
        <div className="grid shrink-0 grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-x-3 gap-y-3 border-b border-slate-200 bg-white px-4 py-3 sm:grid-cols-[auto_minmax(0,1fr)_auto_auto] sm:px-5 sm:py-4">
          {page ? <DrillBack page onClose={onClose} tone="dark" testId="card-fdbg-list-back" /> : <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-slate-700"><Landmark className="h-4 w-4 text-white" /></span>}
          <div className="min-w-0">
            <p className="text-sm font-black text-slate-900" style={{ overflowWrap: 'anywhere' }} data-testid="card-fdbg-list-title">FD / BG · {title}</p>
            <p className="text-[10px] font-bold text-slate-500" data-testid="card-fdbg-list-note">{NOTE} · Aaj ki sthiti · {formatDate(info.as_of)}</p>
          </div>
          <div className="col-span-3 row-start-2 flex gap-2 sm:col-span-1 sm:col-start-3 sm:row-start-1">
            <DrillStyleSwitch area="status" page={page} tone="dark" testId="card-fdbg-list-style" />
            <ScopedControl as="button" policy={LOCAL} type="button" onClick={excel} data-testid="card-fdbg-list-excel"
              className="inline-flex h-9 flex-1 items-center justify-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-3 text-xs font-bold text-emerald-800 transition-colors duration-150 hover:bg-emerald-100 sm:flex-none"><FileSpreadsheet className="h-3.5 w-3.5" />Excel</ScopedControl>
            <ScopedControl as="button" policy={LOCAL} type="button" onClick={() => setPrinting(true)} data-testid="card-fdbg-list-pdf"
              className="inline-flex h-9 flex-1 items-center justify-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-3 text-xs font-bold text-rose-800 transition-colors duration-150 hover:bg-rose-100 sm:flex-none"><FileText className="h-3.5 w-3.5" />PDF</ScopedControl>
          </div>
          <ScopedControl as="button" policy={LOCAL} type="button" onClick={onClose} aria-label="Band karo" data-testid="card-fdbg-list-close"
            className="drill-x col-start-3 row-start-1 flex h-9 w-9 items-center justify-center rounded-lg bg-slate-100 transition-colors duration-150 hover:bg-slate-200 sm:col-start-4"><X className="h-4 w-4 text-slate-600" /></ScopedControl>
        </div>
        <div className="min-h-0 min-w-0 flex-1 overflow-auto p-4" style={{ WebkitOverflowScrolling: 'touch' }}>{body(false)}</div>
      </div>
      {printing && (
        <PrintSheet title={`FD / BG · ${title}`} fileName={fileName} onClose={() => setPrinting(false)} testId="card-fdbg-print">
          <div style={{ padding: '4px 24px' }}>
            <p className="text-base font-black text-slate-900">FD / BG · {title}</p>
            <p className="mb-3 text-[11px] font-bold text-slate-500">{NOTE} · Aaj ki sthiti · {formatDate(info.as_of)}</p>
            {body(true)}
          </div>
        </PrintSheet>
      )}
    </div>
  );
};
