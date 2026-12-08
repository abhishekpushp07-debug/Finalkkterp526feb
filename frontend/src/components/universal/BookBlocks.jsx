// The pieces a book page is made of, drawn on screen from the same blocks the PDF and Excel use.
import React, { useState } from 'react';
import { Gem, Sparkle } from 'lucide-react';
import { cellText, delta, fmt, isNumber } from './bookFormat';
import { recentOrder } from '../../hooks/useRecentFirst';

export const SERIF = { fontFamily: "'Noto Serif', Georgia, 'Times New Roman', serif" };
const TONES = { navy: ['#0A1130', '#22315F'], teal: ['#0A5A61', '#13868F'], blue: ['#122C86', '#2C54C6'], green: ['#09613F', '#179A63'],
  purple: ['#45278A', '#7048BD'], rose: ['#86103A', '#BE2753'], gold: ['#7E6020', '#BC9A50'], slate: ['#182033', '#39475F'] };
const PALETTE = ['#101B3F', '#B8944A', '#0E6B6B', '#5B7FCB', '#8A8F9C', '#D9B66B', '#0B7A53', '#B4234C', '#6D45B8', '#2AA7B8'];
const SERIES = ['#101B3F', '#0B7A53', '#B8944A', '#5B7FCB'];
const HEAT = ['#FBEBD0', '#F4CF98', '#E8A862'];
const TAGS = { DUE: 'text-rose-700', ADVANCE: 'text-emerald-700', SETTLED: 'text-slate-500', 'OVER BUDGET': 'text-rose-700', 'WITHIN BUDGET': 'text-emerald-700', 'NO BUDGET': 'text-slate-500' };
const CAPS = 'text-[10px] font-bold uppercase tracking-[0.14em] text-[#9A7A32]';

const Headline = ({ block, unit, testId }) => {
  const moved = delta(block.value, block.was, block.kind, unit);
  return (
    <div data-testid={testId}>
      <p className={CAPS}>{block.label}</p>
      <p className="mt-1 flex items-start gap-1 text-4xl font-bold leading-tight text-slate-900 sm:text-5xl" style={SERIF}>
        <span data-testid={`${testId}-value`}>{fmt(block.value, block.kind, unit, true)}</span><Sparkle className="mt-1 h-4 w-4 fill-[#B8944A] text-[#B8944A]" />
      </p>
      {block.sub && <p className="mt-1 text-xs text-slate-600">{block.sub}</p>}
      {moved && <p className="mt-0.5 text-xs text-slate-600" data-testid={`${testId}-moved`}>{moved}</p>}
    </div>
  );
};

const Tile = ({ item, unit, testId }) => {
  const [dark, light] = TONES[item.tone] || TONES.navy;
  const under = [item.sub, delta(item.value, item.was, item.kind, unit, true)].filter(Boolean).join(' · ');
  return (
    <div data-testid={testId} className="relative min-w-0 overflow-hidden rounded-xl px-3 pb-2.5 pt-2.5 text-white shadow-[0_6px_16px_rgba(16,27,63,0.22)] ring-1 ring-inset ring-white/40"
      style={{ backgroundImage: `linear-gradient(115deg, transparent 40%, rgba(255,255,255,0.09) 40%, rgba(255,255,255,0.09) 60%, transparent 60%), linear-gradient(135deg, ${dark}, ${light})` }}>
      <p className="line-clamp-2 text-[9px] font-semibold uppercase leading-tight tracking-[0.12em] text-white/85">{item.label}</p>
      <p className="mt-1 break-words text-base font-extrabold leading-tight tabular-nums sm:text-lg" style={{ overflowWrap: 'anywhere' }} data-testid={`${testId}-value`}>{fmt(item.value, item.kind, unit, true)}</p>
      <p className="mt-0.5 min-h-[14px] truncate text-[10px] text-white/80">{under}</p>
    </div>
  );
};

const Tiles = ({ block, unit, testId }) => (
  <div data-testid={testId}>
    {block.title && <p className={`${CAPS} mb-2`}>{block.title}</p>}
    <div className="grid grid-cols-[repeat(2,minmax(0,1fr))] gap-2.5 md:grid-cols-4">
      {block.items.map((item, index) => <Tile key={`${item.label}-${index}`} item={item} unit={unit} testId={`${testId}-${index}`} />)}
    </div>
  </div>
);

const Donut = ({ block, unit, testId }) => {
  const slices = block.slices.length > 8
    ? [...block.slices.slice(0, 7), { label: `Other (${block.slices.length - 7})`, value: block.slices.slice(7).reduce((sum, s) => sum + s.value, 0) }] : block.slices;
  const total = slices.reduce((sum, s) => sum + s.value, 0);
  let turned = 0;
  return (
    <div data-testid={testId}>
      <p className={CAPS}>{block.title}</p>
      <div className="mt-2 flex flex-col gap-4 sm:flex-row sm:items-center">
        <div className="relative h-36 w-36 shrink-0">
          <svg viewBox="0 0 42 42" className="h-full w-full -rotate-90">
            {slices.map((slice, index) => {
              const share = slice.value / total * 100, start = turned;
              turned += share;
              return <circle key={slice.label} cx="21" cy="21" r="15.9155" fill="none" stroke={PALETTE[index % PALETTE.length]} strokeWidth="6"
                strokeDasharray={`${share} ${100 - share}`} strokeDashoffset={-start} />;
            })}
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-sm font-bold text-slate-900" style={SERIF}>{fmt(total, block.kind, unit, true)}</span>
            <span className="text-[9px] text-slate-500">{block.center}</span>
          </div>
        </div>
        <ul className="min-w-0 flex-1 space-y-1.5">
          {slices.map((slice, index) => (
            <li key={slice.label} className="flex items-center gap-2 text-xs">
              <span className="h-2.5 w-2.5 shrink-0 rounded-sm" style={{ background: PALETTE[index % PALETTE.length] }} />
              <span className="min-w-0 flex-1 truncate font-semibold text-slate-800">{slice.label}</span>
              <span className="tabular-nums text-slate-800">{fmt(slice.value, block.kind, unit, true)}</span>
              <span className="w-14 text-right tabular-nums text-slate-500">{fmt(slice.value / total * 100, 'pct')}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
};

const Bars = ({ block, unit, testId }) => {
  const top = Math.max(...block.rows.map(row => Math.abs(row.value))) || 1;
  return (
    <div data-testid={testId}>
      <p className={CAPS}>{block.title}</p>
      <ul className="mt-2 space-y-1.5">
        {block.rows.map((row, index) => (
          <li key={`${row.label}-${index}`} className="grid grid-cols-[minmax(0,34%)_minmax(0,1fr)] items-center gap-2 text-xs">
            <span className="truncate text-slate-800">{row.label}</span>
            <span className="flex min-w-0 items-center gap-2">
              <span className="h-2.5 shrink-0 rounded-sm" style={{ width: `${Math.max(Math.abs(row.value) / top * 72, 0.6)}%`, background: row.value < 0 ? '#B4234C' : index === 0 ? '#B8944A' : '#101B3F' }} />
              <span className="whitespace-nowrap font-bold tabular-nums text-slate-900">{fmt(row.value, block.kind, unit, true)}</span>
            </span>
          </li>
        ))}
      </ul>
      {block.more > 0 && <p className="mt-1.5 text-[11px] text-slate-500">+ {block.more} more, listed in the table</p>}
    </div>
  );
};

const Columns = ({ block, unit, testId }) => {
  const top = Math.max(...block.series.flatMap(one => one.values.map(value => Math.abs(value || 0)))) || 1;
  const tint = index => SERIES[index % SERIES.length];
  return (
    <div data-testid={testId}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className={CAPS}>{block.title}</p>
        <p className="flex gap-3 text-[11px] text-slate-700">
          {block.series.map((one, index) => <span key={one.name} className="flex items-center gap-1"><i className="h-2.5 w-2.5 rounded-sm" style={{ background: tint(index) }} />{one.name}</span>)}
        </p>
      </div>
      <div className="mt-2 overflow-x-auto">
        <div className="flex h-44 items-end gap-1 border-b border-slate-200" style={{ minWidth: block.categories.length * 44 }}>
          {block.categories.map((name, at) => (
            <div key={name} className="flex h-full min-w-0 flex-1 flex-col justify-end">
              <div className="flex flex-1 items-end justify-center gap-0.5">
                {block.series.map((one, index) => (
                  <div key={one.name} title={`${one.name}: ${fmt(one.values[at], block.kind, unit, true)}`} className="w-3.5 rounded-t-sm sm:w-5"
                    style={{ height: `${Math.max(Math.abs(one.values[at] || 0) / top * 100, 0.5)}%`, background: (one.values[at] || 0) < 0 ? '#B4234C' : tint(index) }} />
                ))}
              </div>
              <p className="truncate pt-1 text-center text-[9px] text-slate-500">{name}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

const STEP = 100;
const heatOf = (block) => {
  const tops = Object.fromEntries((block.heat || []).map(key => [key, Math.max(...block.rows.map(row => Math.abs(row[key] || 0)), 0)]));
  return (row, key) => (tops[key] && row[key] ? HEAT[Math.min(2, Math.floor(Math.abs(row[key]) / tops[key] * 3))] : undefined);
};

// A dated table is the kind Recent First turns (screen only); tables with inline totals keep their order.
export const datedColumn = block => (block.type === 'table' && !block.rows.some(row => row._total) ? block.columns.find(col => col.kind === 'date') : undefined);

const DataTable = ({ block, unit, testId, recent }) => {
  const [shown, setShown] = useState(STEP);
  const heat = heatOf(block);
  const dated = recent && datedColumn(block);
  const rows = dated ? recentOrder(block.rows, true, dated.key) : block.rows;
  const align = col => (isNumber(col) ? 'text-right tabular-nums whitespace-nowrap' : 'text-left');
  return (
    <div data-testid={testId}>
      <p className="mb-2 text-sm font-bold text-slate-900">{block.title}</p>
      <div className="overflow-x-auto rounded-xl border border-[#5CC6D6]">
        <table className="w-full min-w-max border-collapse text-xs">
          <thead>
            <tr className="bg-[#0E6B6B] text-white">
              {block.columns.map(col => <th key={col.key} className={`px-2.5 py-2 font-bold ${align(col)}`}>{col.label}</th>)}
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, shown).map((row, index) => (
              <tr key={index} className={row._total ? 'bg-[#E9EEF6] font-bold' : index % 2 ? 'bg-[#F3F6FA]' : 'bg-white'}>
                {block.columns.map(col => <td key={col.key} className={`max-w-[260px] border-t border-slate-200 px-2.5 py-1.5 text-slate-800 ${align(col)}`} style={{ background: heat(row, col.key) }}>{row._total && [null, undefined, ''].includes(row[col.key]) ? '' : cellText(row, col, unit)}</td>)}
              </tr>
            ))}
            {block.total && shown >= block.rows.length && (
              <tr className="bg-[#E3F1F1] font-bold" data-testid={`${testId}-total`}>
                {block.columns.map(col => <td key={col.key} className={`border-t-2 border-[#0E6B6B] px-2.5 py-2 text-slate-900 ${align(col)}`}>{[null, undefined, ''].includes(block.total[col.key]) ? '' : cellText(block.total, col, unit)}</td>)}
              </tr>
            )}
          </tbody>
        </table>
      </div>
      {shown < block.rows.length && (
        <button type="button" onClick={() => setShown(count => count + STEP * 3)} data-testid={`${testId}-more`}
          className="mt-2 rounded-full border border-slate-300 bg-white px-4 py-1.5 text-xs font-bold text-slate-800 transition-colors hover:bg-slate-50">
          Show more rows ({block.rows.length - shown} left)
        </button>
      )}
      {block.note && <p className="mt-1.5 text-[11px] leading-relaxed text-slate-500">{block.note}</p>}
    </div>
  );
};

const Facts = ({ block, testId }) => (
  <dl className="space-y-1.5 text-sm" data-testid={testId}>
    {block.items.map(([label, text]) => <div key={label}><dt className="inline font-bold text-slate-900">{label}</dt> <dd className="inline text-slate-700">{text}</dd></div>)}
  </dl>
);

const Bullets = ({ block, testId }) => (
  <ul className="space-y-1 text-sm text-slate-800" data-testid={testId}>
    {block.items.map(text => <li key={text} className="flex gap-2"><span className="mt-[5px] h-1.5 w-1.5 shrink-0 rotate-45 bg-[#B8944A]" />{text}</li>)}
  </ul>
);

const KINDS = { headline: Headline, tiles: Tiles, donut: Donut, bars: Bars, columns: Columns, table: DataTable, facts: Facts, bullets: Bullets };

export const Blocks = ({ blocks, unit, prefix, recent = false }) => (
  <div className="space-y-6">
    {blocks.map((block, index) => {
      const testId = `${prefix}-${block.type}-${index}`;
      if (block.type === 'note') return <p key={testId} className="text-xs leading-relaxed text-slate-500" data-testid={testId}>{block.text}</p>;
      if (block.type === 'heading') return <h3 key={testId} className="border-t border-slate-200 pt-5 text-lg font-bold text-slate-900" style={SERIF} data-testid={testId}>{block.text}</h3>;
      const Kind = KINDS[block.type];
      return Kind ? <Kind key={testId} block={block} unit={unit} testId={testId} recent={recent} /> : null;
    })}
  </div>
);

export const ChapterTitle = ({ text, testId }) => (
  <div data-testid={testId}>
    <h2 className="flex items-center gap-2 text-2xl font-bold text-slate-900" style={SERIF}><Gem className="h-5 w-5 shrink-0 fill-[#6E9CF4] text-[#2A52C4]" />{text}</h2>
    <div className="mt-2 h-[2px] rounded-full" style={{ background: 'linear-gradient(90deg,#0E6B6B,#B8944A,#B4234C)' }} />
  </div>
);

export const NamePlate = ({ page, testId }) => (
  <div className="rounded-xl border border-[#9AD0D8] bg-[#EDF6F7] px-4 py-3" data-testid={testId}>
    <p className="flex flex-wrap items-baseline gap-2 text-lg font-bold text-slate-900" style={SERIF}>
      <span data-testid={`${testId}-title`}>{page.title}</span>
      {page.tag && <span className={`text-[10px] font-bold uppercase tracking-[0.14em] ${TAGS[page.tag] || 'text-teal-700'}`} style={{ fontFamily: 'inherit' }}>{page.tag}</span>}
    </p>
    {page.subtitle && <p className="mt-0.5 text-xs text-slate-600">{page.subtitle}</p>}
  </div>
);
