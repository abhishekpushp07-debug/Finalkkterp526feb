// The pieces of the Dues & Advance Book: the always-on meaning strip, Saar, one chapter per type, one card per individual.
import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight, ChevronDown, CornerDownRight } from 'lucide-react';
import { ChapterTitle, SERIF } from '../universal/BookBlocks';
import { fmt, moneyText } from '../universal/bookFormat';
import { ledgerLink } from '../../services/duesBook';

const STEP = 50;
const TONE = {
  DUES: { text: 'text-rose-700', chip: 'bg-rose-50 text-rose-700 ring-rose-200' },
  ADVANCE: { text: 'text-teal-700', chip: 'bg-teal-50 text-teal-700 ring-teal-200' },
  SETTLED: { text: 'text-slate-500', chip: 'bg-slate-100 text-slate-600 ring-slate-200' },
};
// The money columns of a chapter: Pehle ka baaki (a first date), Jama (a type holding jama), Mool + Byaaj baaki (lender) — Phase 2.7c.
const GRID = 'sm:grid-cols-[minmax(0,1.7fr)_repeat(var(--dues-cols),minmax(0,1fr))_88px]';
const across = cols => ({ '--dues-cols': 3 + Number(cols.ranged) + Number(cols.jama) + 2 * Number(cols.lender) });
const columnsOf = (book, total) => ({ ranged: !book.period.whole, jama: total.jama > 0, lender: 'principal_due' in total });
const loanOf = (line, key) => (line.status === 'DUES' && key in line ? rupees(line[key]) : '—');
const CAPS = 'text-[10px] font-bold uppercase tracking-[0.14em] text-[#9A7A32]';

export const rupees = value => moneyText(value, 'exact');
// "Pehle ka baaki" carries its side in words: minus = dues, plus = advance.
export const beforeText = value => (Math.floor(Math.abs(value) + 0.5) ? `${rupees(Math.abs(value))} ${value < 0 ? 'dues' : 'advance'}` : '—');
export const people = count => `${fmt(count, 'count')} ${count === 1 ? 'individual' : 'individuals'}`;

export const Legend = () => (
  <div data-testid="dues-book-legend" data-print-keep className="flex flex-wrap gap-x-6 gap-y-1.5 rounded-2xl border border-[#E6D9B8] bg-[#FBF6EA] px-4 py-3 text-xs text-slate-800 sm:text-sm">
    <span><b className="text-rose-700">DUES</b> = humein dena hai</span>
    <span><b className="text-teal-700">ADVANCE</b> = unse lena hai <span className="text-slate-500">(hamara paisa unke paas hai)</span></span>
    <span><b className="text-slate-600">SETTLED</b> = hisaab barabar</span>
    <span><b className="rounded bg-yellow-100 px-1 text-yellow-800">Peela</b> = supplier ka challan jiska bill abhi nahi bana (Bill bana mein juda)</span>
    <span><b className="text-slate-600">Jama</b> = unke paas pada hamara jama, wapas lena hai <span className="text-slate-500">(Payment hua ka hissa, sirf jaankari)</span></span>
    <span><b className="text-slate-600">Lender</b>: Baaki = mool + byaaj <span className="text-slate-500">(alag column)</span></span>
    <span className="text-slate-500">Final Rejected = ginti mein nahi</span>
  </div>
);

const Chip = ({ status, className = '' }) => (
  <span className={`inline-block rounded-full px-2.5 py-0.5 text-[10px] font-bold tracking-wider ring-1 ring-inset ${TONE[status].chip} ${className}`}>{status}</span>
);

const Challan = ({ value, testId }) => (value > 0
  ? <span className="mt-0.5 block whitespace-nowrap rounded bg-yellow-100 px-1.5 text-[11px] font-semibold text-yellow-800" data-testid={testId}>isme challan {rupees(value)}</span> : null);

const Cell = ({ label, children, tone = 'text-slate-800', testId }) => (
  <span className="flex min-w-0 items-baseline justify-between gap-2 sm:block sm:text-right">
    <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400 sm:hidden">{label}</span>
    <span className={`whitespace-nowrap tabular-nums ${tone}`} data-testid={testId}>{children}</span>
  </span>
);

// Sirf jaankari cells: the jama inside Payment hua, a lender's baaki split. Shown only in a chapter that has them.
const Side = ({ cols, line, testId }) => (
  <>
    {cols.jama && <Cell label="Jama (lena hai)" tone="text-slate-500" testId={`${testId}-jama`}>{line.jama ? rupees(line.jama) : '—'}</Cell>}
    {cols.lender && <Cell label="Mool baaki" tone="text-slate-600" testId={`${testId}-mool`}>{loanOf(line, 'principal_due')}</Cell>}
    {cols.lender && <Cell label="Byaaj baaki" tone="text-slate-600" testId={`${testId}-byaaj`}>{loanOf(line, 'interest_due')}</Cell>}
  </>
);

// One line of the book: the same columns for an individual, a site and a total.
const Line = ({ title, line, cols, bold, testId }) => (
  <div className={`grid items-center gap-x-3 gap-y-1.5 ${GRID} ${bold ? 'text-sm font-bold' : 'text-[13px]'}`} style={across(cols)} data-testid={testId} data-status={line.status}>
    <div className="flex min-w-0 items-center justify-between gap-2">{title}<Chip status={line.status} className="shrink-0 sm:hidden" /></div>
    <div className="grid gap-y-1 sm:contents">
      {cols.ranged && <Cell label="Pehle ka baaki" tone="text-slate-600">{beforeText(line.before)}</Cell>}
      <Cell label="Bill bana">{rupees(line.billed)}<Challan value={line.challan} testId={`${testId}-challan`} /></Cell>
      <Cell label="Payment hua">{rupees(line.paid)}</Cell>
      <Side cols={cols} line={line} testId={testId} />
      <Cell label="Baaki" tone={TONE[line.status].text}>{rupees(line.baaki)}</Cell>
    </div>
    <div className="hidden text-right sm:block"><Chip status={line.status} /></div>
  </div>
);

const SiteLine = ({ book, party, site, cols, canLedger }) => {
  const title = <span className="flex min-w-0 items-center gap-1.5 text-slate-700"><CornerDownRight className="h-3.5 w-3.5 shrink-0 text-slate-400" /><span className="truncate">{site.site_name}</span>
    {canLedger && <ArrowUpRight className="h-3.5 w-3.5 shrink-0 text-[#2A52C4]" />}</span>;
  const testId = `dues-site-${party.id}-${site.site_id || 'none'}`;
  const body = <Line title={title} line={site} cols={cols} testId={`${testId}-line`} />;
  const box = 'block border-t border-slate-200/70 px-4 py-2.5';
  return canLedger
    ? <Link to={ledgerLink(book, party, site)} title="Is site ki ledger kholo" data-testid={testId} className={`${box} transition-colors hover:bg-[#E9EEF6]`}>{body}</Link>
    : <div data-testid={testId} className={box}>{body}</div>;
};

const PartyCard = ({ book, party, cols, canLedger, allOpen }) => {
  const [open, setOpen] = useState(false);
  const shown = open || allOpen;
  const title = (
    <span className="flex min-w-0 items-center gap-2">
      <ChevronDown className={`h-4 w-4 shrink-0 text-slate-400 transition-transform duration-150 ${shown ? 'rotate-180' : ''}`} />
      <span className="min-w-0">
        <span className="block truncate text-slate-900" data-testid={`dues-party-name-${party.id}`}>{party.name}</span>
        <span className="block truncate text-[11px] font-normal text-slate-500">{book.first_line} · {party.sites.length} {party.sites.length === 1 ? 'site' : 'sites'}</span>
      </span>
    </span>
  );
  return (
    <article data-print-keep className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-[0_2px_10px_rgba(16,27,63,0.04)]" data-testid={`dues-party-${party.id}`}>
      <button type="button" onClick={() => setOpen(value => !value)} aria-expanded={shown} data-testid={`dues-party-toggle-${party.id}`}
        className="block w-full px-4 py-3 text-left transition-colors hover:bg-slate-50">
        <Line title={title} line={party} cols={cols} bold testId={`dues-party-line-${party.id}`} />
      </button>
      {shown && (
        <div className="bg-[#F6F8FB]" data-testid={`dues-party-sites-${party.id}`}>
          {party.sites.map(site => <SiteLine key={site.site_id || 'none'} book={book} party={party} site={site} cols={cols} canLedger={canLedger} />)}
        </div>
      )}
    </article>
  );
};

const Head = ({ cols, testId }) => (
  <div className={`hidden gap-x-3 px-4 text-[10px] font-bold uppercase tracking-wider text-slate-500 sm:grid ${GRID}`} style={across(cols)} data-print-head data-testid={testId}>
    <span>Individual</span>
    {cols.ranged && <span className="text-right">Pehle ka baaki</span>}
    <span className="text-right">Bill bana</span><span className="text-right">Payment hua</span>
    {cols.jama && <span className="text-right">Jama (lena hai)</span>}
    {cols.lender && <><span className="text-right">Mool baaki</span><span className="text-right">Byaaj baaki</span></>}
    <span className="text-right">Baaki</span><span className="text-right">Status</span>
  </div>
);

const Both = ({ label, tone, value, testId }) => (
  <span className="flex min-w-0 items-baseline justify-between gap-2 sm:block sm:text-right">
    <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-500 sm:block">{label}</span>
    <span className={`whitespace-nowrap tabular-nums ${tone}`} data-testid={testId}>{value}</span>
  </span>
);

// The sum of a type (or of the whole book): dues and advance stay two figures.
const Jod = ({ label, total, cols, testId }) => (
  <div data-print-keep className={`grid items-center gap-x-3 gap-y-1.5 rounded-2xl bg-[#E9EEF6] px-4 py-3 text-sm font-bold text-slate-900 ${GRID}`} style={across(cols)} data-testid={testId}>
    <div className="min-w-0"><span className="block truncate">{label}</span><span className="block text-[11px] font-normal text-slate-600">{people(total.count)}</span></div>
    <div className="grid gap-y-1 sm:contents">
      {cols.ranged && <Cell label="Pehle ka baaki" tone="text-slate-600">{beforeText(total.before)}</Cell>}
      <Cell label="Bill bana">{rupees(total.billed)}<Challan value={total.challan} testId={`${testId}-challan`} /></Cell>
      <Cell label="Payment hua">{rupees(total.paid)}</Cell>
      {cols.jama && <Cell label="Jama (lena hai)" tone="text-slate-500" testId={`${testId}-jama`}>{rupees(total.jama)}</Cell>}
      {cols.lender && <Cell label="Mool baaki" tone="text-slate-600" testId={`${testId}-mool`}>{rupees(total.principal_due)}</Cell>}
      {cols.lender && <Cell label="Byaaj baaki" tone="text-slate-600" testId={`${testId}-byaaj`}>{rupees(total.interest_due)}</Cell>}
      <Both label="Dues" tone="text-rose-700" value={rupees(total.dues)} testId={`${testId}-dues`} />
    </div>
    <Both label="Advance" tone="text-teal-700" value={rupees(total.advance)} testId={`${testId}-advance`} />
  </div>
);

// recent: Recent First on screen = the latest bill / payment first (same figures); print keeps the book's order.
export const TypeChapter = ({ book, type, canLedger, allOpen, recent = false }) => {
  const [shown, setShown] = useState(STEP);
  const cols = columnsOf(book, type.total);
  const parties = recent && !allOpen ? [...type.parties].sort((a, b) => ((a.last_at || '') < (b.last_at || '') ? 1 : (a.last_at || '') > (b.last_at || '') ? -1 : 0)) : type.parties;
  const list = allOpen ? parties : parties.slice(0, shown);
  return (
    <section className="space-y-3" data-testid={`dues-type-${type.type}`}>
      <div data-print-head>
        <ChapterTitle text={type.label} testId={`dues-type-title-${type.type}`} />
        <p className="mt-2 text-xs text-slate-600">{people(type.total.count)} · <b className="text-rose-700">{type.total.dues_count} par dues</b> · <b className="text-teal-700">{type.total.advance_count} ke paas advance</b> · {type.total.settled_count} settled</p>
      </div>
      <Head cols={cols} testId={`dues-type-head-${type.type}`} />
      {list.map(party => <PartyCard key={party.id} book={book} party={party} cols={cols} canLedger={canLedger} allOpen={allOpen} />)}
      {!allOpen && shown < type.parties.length && (
        <button type="button" onClick={() => setShown(count => count + STEP * 2)} data-testid={`dues-type-more-${type.type}`}
          className="rounded-full border border-slate-300 bg-white px-4 py-1.5 text-xs font-bold text-slate-800 transition-colors hover:bg-slate-50">
          Aur dikhao ({type.parties.length - shown} baaki)
        </button>
      )}
      <Jod label={`${type.label} ka jod`} total={type.total} cols={cols} testId={`dues-type-total-${type.type}`} />
    </section>
  );
};

const TILE = { rose: ['#86103A', '#BE2753'], teal: ['#0A5A61', '#13868F'], navy: ['#0A1130', '#22315F'], slate: ['#182033', '#39475F'] };
const Tile = ({ tone, label, value, sub, testId }) => (
  <div data-testid={testId} className="relative min-w-0 overflow-hidden rounded-xl px-3.5 pb-3 pt-3 text-white shadow-[0_6px_16px_rgba(16,27,63,0.22)] ring-1 ring-inset ring-white/40"
    style={{ backgroundImage: `linear-gradient(115deg, transparent 40%, rgba(255,255,255,0.09) 40%, rgba(255,255,255,0.09) 60%, transparent 60%), linear-gradient(135deg, ${TILE[tone][0]}, ${TILE[tone][1]})` }}>
    <p className="text-[9px] font-semibold uppercase leading-tight tracking-[0.12em] text-white/85">{label}</p>
    <p className="mt-1 break-words text-lg font-extrabold leading-tight tabular-nums sm:text-xl" style={{ overflowWrap: 'anywhere' }} data-testid={`${testId}-value`}>{value}</p>
    <p className="mt-0.5 truncate text-[11px] text-white/80">{sub}</p>
  </div>
);

export const Saar = ({ book }) => {
  const total = book.summary, ranged = !book.period.whole, lender = 'principal_due' in total;
  const right = 'px-2.5 py-2 text-right tabular-nums whitespace-nowrap';
  const info = `${right} text-slate-500`;
  const loan = (t, key) => (key in t ? rupees(t[key]) : '—');
  return (
    <section className="space-y-4" data-testid="dues-book-saar">
      <ChapterTitle text="Saar" testId="dues-book-saar-title" />
      <div className="grid grid-cols-[repeat(2,minmax(0,1fr))] gap-2.5 md:grid-cols-4" data-print-keep>
        <Tile tone="rose" label="Kul Dues · humein dena hai" value={rupees(total.dues)} sub={`${people(total.dues_count)} ko`} testId="dues-tile-dues" />
        <Tile tone="teal" label="Kul Advance · unse lena hai" value={rupees(total.advance)} sub={`${people(total.advance_count)} ke paas`} testId="dues-tile-advance" />
        <Tile tone="navy" label="Kitne individuals par dues" value={fmt(total.dues_count, 'count')} sub={`kul ${people(total.count)} me se`} testId="dues-tile-dues-count" />
        <Tile tone="slate" label="Settled · hisaab barabar" value={fmt(total.settled_count, 'count')} sub="individuals" testId="dues-tile-settled" />
      </div>
      <div data-print-keep>
        <p className={`${CAPS} mb-2`}>Type-wise <span className="font-semibold normal-case tracking-normal text-slate-500">· Jama aur lender ka mool / byaaj sirf jaankari, jod mein nahi</span></p>
        <div className="overflow-x-auto rounded-xl border border-[#5CC6D6]">
          <table className="w-full min-w-max border-collapse text-xs" data-testid="dues-book-type-table">
            <thead>
              <tr className="bg-[#0E6B6B] text-white">
                <th className="px-2.5 py-2 text-left font-bold">Individual type</th><th className={`${right} font-bold`}>Individuals</th>
                {ranged && <th className={`${right} font-bold`}>Pehle ka baaki</th>}
                <th className={`${right} font-bold`}>Bill bana</th><th className={`${right} font-bold`}>Payment hua</th>
                <th className={`${right} font-bold`}>Dues (dena hai)</th><th className={`${right} font-bold`}>Advance (lena hai)</th>
                <th className={`${right} font-semibold text-white/80`}>Jama (lena hai)</th>
                {lender && <><th className={`${right} font-semibold text-white/80`}>Lender mool baaki</th><th className={`${right} font-semibold text-white/80`}>Lender byaaj baaki</th></>}
              </tr>
            </thead>
            <tbody>
              {book.types.map((type, index) => (
                <tr key={type.type} className={index % 2 ? 'bg-[#F3F6FA]' : 'bg-white'} data-testid={`dues-type-row-${type.type}`}>
                  <td className="border-t border-slate-200 px-2.5 py-1.5 font-semibold text-slate-800">{type.label}</td>
                  <td className={`border-t border-slate-200 ${right}`}>{fmt(type.total.count, 'count')}</td>
                  {ranged && <td className={`border-t border-slate-200 text-slate-600 ${right}`}>{beforeText(type.total.before)}</td>}
                  <td className={`border-t border-slate-200 ${right}`}>{rupees(type.total.billed)}<Challan value={type.total.challan} testId={`dues-type-row-${type.type}-challan`} /></td>
                  <td className={`border-t border-slate-200 ${right}`}>{rupees(type.total.paid)}</td>
                  <td className={`border-t border-slate-200 font-bold text-rose-700 ${right}`}>{rupees(type.total.dues)}</td>
                  <td className={`border-t border-slate-200 font-bold text-teal-700 ${right}`}>{rupees(type.total.advance)}</td>
                  <td className={`border-t border-slate-200 ${info}`} data-testid={`dues-type-row-${type.type}-jama`}>{type.total.jama ? rupees(type.total.jama) : '—'}</td>
                  {lender && <><td className={`border-t border-slate-200 ${info}`} data-testid={`dues-type-row-${type.type}-mool`}>{loan(type.total, 'principal_due')}</td>
                    <td className={`border-t border-slate-200 ${info}`} data-testid={`dues-type-row-${type.type}-byaaj`}>{loan(type.total, 'interest_due')}</td></>}
                </tr>
              ))}
              <tr className="bg-[#E3F1F1] font-bold" data-testid="dues-type-row-total">
                <td className="border-t-2 border-[#0E6B6B] px-2.5 py-2 text-slate-900">Kul jod</td>
                <td className={`border-t-2 border-[#0E6B6B] ${right}`}>{fmt(total.count, 'count')}</td>
                {ranged && <td className={`border-t-2 border-[#0E6B6B] ${right}`}>{beforeText(total.before)}</td>}
                <td className={`border-t-2 border-[#0E6B6B] ${right}`}>{rupees(total.billed)}<Challan value={total.challan} testId="dues-type-row-total-challan" /></td>
                <td className={`border-t-2 border-[#0E6B6B] ${right}`}>{rupees(total.paid)}</td>
                <td className={`border-t-2 border-[#0E6B6B] text-rose-700 ${right}`}>{rupees(total.dues)}</td>
                <td className={`border-t-2 border-[#0E6B6B] text-teal-700 ${right}`}>{rupees(total.advance)}</td>
                <td className={`border-t-2 border-[#0E6B6B] ${info}`} data-testid="dues-type-row-total-jama">{rupees(total.jama)}</td>
                {lender && <><td className={`border-t-2 border-[#0E6B6B] ${info}`} data-testid="dues-type-row-total-mool">{rupees(total.principal_due)}</td>
                  <td className={`border-t-2 border-[#0E6B6B] ${info}`} data-testid="dues-type-row-total-byaaj">{rupees(total.interest_due)}</td></>}
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>
  );
};

// What counts in the two columns: the ledger's own rule, printed so nobody has to guess.
export const Basis = ({ basis }) => (
  <section className="rounded-2xl border border-slate-200 bg-white px-4 py-4 sm:px-6" data-testid="dues-book-basis" data-print-keep>
    <h3 className="text-lg font-bold text-slate-900" style={SERIF}>Kya ginta hai</h3>
    <p className="mt-1 text-xs text-slate-500">Wahi jo us individual ki ledger ginti hai. Is book ka apna koi alag niyam nahi.</p>
    <div className="mt-3 grid gap-4 sm:grid-cols-3">
      {[['Bill bana', basis.billed], ['Payment hua', basis.paid], ['Sirf jaankari', basis.info || []]].map(([name, items]) => (
        <div key={name}>
          <p className={CAPS}>{name}</p>
          <ul className="mt-1.5 space-y-1 text-sm text-slate-800">
            {items.map(text => <li key={text} className="flex gap-2"><span className="mt-[7px] h-1.5 w-1.5 shrink-0 rotate-45 bg-[#B8944A]" />{text}</li>)}
          </ul>
        </div>
      ))}
    </div>
  </section>
);
