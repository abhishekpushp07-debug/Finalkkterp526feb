import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ExternalLink, FileText, History, ImagePlus, ImageMinus, Loader2, PencilLine } from 'lucide-react';
import axios from '../../services/managedAxios';
import { useAuth } from '../../context/AuthContext';
import { formatCurrency } from '../../services/api';
import { ScopedControl } from '../access/ScopedControl';
import { clock } from './trackingFormat';
import { entryLabel, entryLink, historyLink } from './entryLinks';

const LOCAL = { action: 'local' };
const ACTIONS = { created: ['Banaya', 'bg-emerald-100 text-emerald-800'], updated: ['Badla', 'bg-amber-100 text-amber-800'],
  deleted: ['Hataya', 'bg-red-100 text-red-800'], added: ['Photo lagayi', 'bg-sky-100 text-sky-800'], removed: ['Photo hatayi', 'bg-red-100 text-red-800'] };

const Chip = ({ action }) => {
  const [label, tone] = ACTIONS[action] || [action || 'Badla', 'bg-slate-100 text-slate-700'];
  return <span className={`shrink-0 rounded-full px-2 py-0.5 text-[11px] font-bold ${tone}`}>{label}</span>;
};

const Title = ({ row }) => (
  <span className="min-w-0 truncate text-sm">
    <b className="text-slate-900">{entryLabel(row.module)}</b>
    {row.number ? ` ${row.number}` : ''}{row.name ? ` · ${row.name}` : ''}{typeof row.amount === 'number' ? ` · ${formatCurrency(row.amount)}` : ''}
  </span>
);

const OpenLink = ({ to, testId }) => (to ? (
  <Link to={to} className="inline-flex shrink-0 items-center gap-1 text-xs font-bold text-teal-700 underline-offset-2 hover:underline" data-testid={testId}>
    Kholo<ExternalLink className="h-3 w-3" />
  </Link>
) : null);

const EditRow = ({ row, canHistory, index }) => {
  const [open, setOpen] = useState(false);
  const to = row.action === 'deleted' ? null : entryLink(row.module, row.record_id, row.parent_id);
  return (
    <li className="border-b border-slate-100 px-3 py-2 last:border-0" data-testid={`activity-edit-${index}`}>
      <div className="flex flex-wrap items-center gap-2">
        <span className="w-16 shrink-0 tabular-nums text-xs text-slate-500">{clock(row.at)}</span>
        <Chip action={row.action} />
        <Title row={row} />
        <span className="ml-auto flex items-center gap-3">
          {row.changes.length > 0 && <ScopedControl as="button" policy={LOCAL} type="button" onClick={() => setOpen(o => !o)} data-testid={`activity-edit-changes-${index}`}
            className="text-xs font-semibold text-amber-800 hover:underline">{row.changes.length} badlav {open ? '▴' : '▾'}</ScopedControl>}
          <OpenLink to={to} testId={`activity-edit-open-${index}`} />
          {canHistory && row.record_id && <Link to={historyLink(row.module, row.record_id)} className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600 hover:underline" data-testid={`activity-edit-history-${index}`}><History className="h-3 w-3" />History</Link>}
        </span>
      </div>
      {row.also.length > 0 && <p className="mt-0.5 pl-1 text-[11px] text-slate-500">Saath mein: {row.also.map(entryLabel).join(', ')}</p>}
      {open && (
        <div className="mt-1 space-y-1.5 pl-1">
          {row.changes.map(c => (
            <div key={c.field} className="text-[11px]">
              <p className="font-semibold text-slate-700 break-words">{c.field.replace(/_/g, ' ')}</p>
              <div className="mt-0.5 grid grid-cols-2 gap-1">
                <span className="min-w-0 rounded bg-red-50 px-2 py-0.5 text-red-800 break-words">{c.old}</span>
                <span className="min-w-0 rounded bg-emerald-50 px-2 py-0.5 text-emerald-800 break-words">{c.new}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </li>
  );
};

const PhotoRow = ({ row, index }) => (
  <li className="flex flex-wrap items-center gap-2 border-b border-slate-100 px-3 py-2 last:border-0" data-testid={`activity-photo-${index}`}>
    <span className="w-16 shrink-0 tabular-nums text-xs text-slate-500">{clock(row.at)}</span>
    <Chip action={row.action} />
    {row.kind === 'pdf' ? <FileText className="h-4 w-4 shrink-0 text-slate-400" /> : row.action === 'removed' ? <ImageMinus className="h-4 w-4 shrink-0 text-slate-400" /> : <ImagePlus className="h-4 w-4 shrink-0 text-slate-400" />}
    <span className="min-w-0 truncate text-xs text-slate-600" title={row.file_name}>{row.file_name}</span>
    <span className="text-xs text-slate-400">par</span>
    <Title row={row} />
    <span className="ml-auto"><OpenLink to={row.missing ? null : entryLink(row.module, row.entity_id, row.parent_id)} testId={`activity-photo-open-${index}`} /></span>
  </li>
);

const Block = ({ icon: Icon, title, empty, children, count, testId }) => (
  <div data-testid={testId}>
    <p className="mb-2 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-500"><Icon className="h-4 w-4" />{title} ({count})</p>
    {count ? <ul className="max-h-80 overflow-y-auto rounded-lg border border-slate-200 bg-white">{children}</ul> : <p className="text-sm text-slate-500">{empty}</p>}
  </div>
);

// Kya edit kiya + kaunsi photo lagayi/hatayi, for one employee on one day. Every row links to its entry.
export const ActivityList = ({ userId, day, stacked = false }) => {
  const { user } = useAuth();
  const [state, setState] = useState({ data: null, loading: true, error: null });
  useEffect(() => {
    let live = true;
    axios.get('/api/employee-tracking/activity', { params: { user_id: userId, day } })
      .then(res => live && setState({ data: res.data, loading: false, error: null }))
      .catch(err => live && setState({ data: null, loading: false, error: err.response?.data?.detail || 'Load nahi hua' }));
    return () => { live = false; };
  }, [userId, day]);
  if (state.loading) return <Loader2 className="h-4 w-4 animate-spin text-slate-400" data-testid={`activity-loading-${userId}-${day}`} />;
  if (state.error) return <p className="text-sm font-semibold text-red-700" data-testid={`activity-error-${userId}-${day}`}>{String(state.error)}</p>;
  const { edits, photos } = state.data;
  const canHistory = Boolean(user?.is_owner || user?.is_super_admin);
  return (
    <div className={`grid gap-4 ${stacked ? '' : 'xl:grid-cols-2'}`} data-testid={`activity-${userId}-${day}`}>
      <Block icon={PencilLine} title="Kya edit kiya" count={edits.length} empty="Is din koi entry banayi ya badli nahi." testId="activity-edits">
        {edits.map((row, i) => <EditRow key={`${row.at}-${i}`} row={row} index={i} canHistory={canHistory} />)}
      </Block>
      <Block icon={ImagePlus} title="Photos / PDF" count={photos.length} empty="Is din koi photo lagayi ya hatayi nahi." testId="activity-photos">
        {photos.map((row, i) => <PhotoRow key={`${row.file_id}-${row.action}`} row={row} index={i} />)}
      </Block>
    </div>
  );
};
