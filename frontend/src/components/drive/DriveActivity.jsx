import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CheckCircle2, Flag, FolderPlus, Loader2, PencilLine, Trash2, Upload, XCircle } from 'lucide-react';
import { apiError, driveActivity } from '../../services/driveApi';
import { historyLink } from '../tracking/entryLinks';
import { whenText } from './driveFormat';

const WHAT = {
  added: { file: 'ne file daali', folder: 'ne folder banaya', icon: Upload, tone: 'bg-teal-100 text-teal-700' },
  renamed: { file: 'ne file ka naam badla', folder: 'ne folder ka naam badla', icon: PencilLine, tone: 'bg-sky-100 text-sky-700' },
  removed: { file: 'ne file hatayi', folder: 'ne folder hataya', icon: Trash2, tone: 'bg-red-100 text-red-700' },
  checked: { file: 'ne file check ki', folder: '', icon: CheckCircle2, tone: 'bg-emerald-100 text-emerald-700' },
  rejected: { file: 'ne file reject ki', folder: '', icon: XCircle, tone: 'bg-red-100 text-red-700' },
  flagged: { file: 'ne file 2nd Opinion me bheji', folder: '', icon: Flag, tone: 'bg-amber-100 text-amber-800' },
};

// Kisne kya daala, badla, hataya ya check kiya: read from the same record as Global History.
export const DriveActivity = ({ root }) => {
  const [state, setState] = useState({ rows: null, error: '' });
  useEffect(() => {
    let live = true;
    setState({ rows: null, error: '' });
    driveActivity(root).then(d => live && setState({ rows: d.events, modules: d.history_module, error: '' }))
      .catch(e => live && setState({ rows: [], error: apiError(e, 'History load nahi hui') }));
    return () => { live = false; };
  }, [root]);
  if (!state.rows) return <div className="flex items-center gap-2 py-10 text-sm text-slate-500" data-testid="drive-activity-loading"><Loader2 className="h-4 w-4 animate-spin" />History aa rahi hai…</div>;
  if (state.error) return <p role="alert" className="rounded-2xl bg-red-50 px-5 py-4 text-sm font-semibold text-red-800" data-testid="drive-activity-error">{state.error}</p>;
  if (!state.rows.length) return <p className="rounded-2xl border border-dashed border-slate-300 bg-white px-4 py-12 text-center text-sm text-slate-600" data-testid="drive-activity-empty">Abhi tak Drive me koi kaam nahi hua.</p>;
  return (
    <ol className="divide-y divide-slate-100 overflow-hidden rounded-2xl border border-slate-200 bg-white" data-testid="drive-activity-list">
      {state.rows.map((row) => {
        const what = WHAT[row.what] || WHAT.added;
        return (
          <li key={row.id} className="flex items-start gap-3 px-4 py-3" data-testid={`drive-activity-${row.id}`} data-what={row.what}>
            <span className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-full ${what.tone}`}>{row.what === 'added' && row.kind === 'folder' ? <FolderPlus className="h-4 w-4" /> : <what.icon className="h-4 w-4" />}</span>
            <div className="min-w-0 flex-1">
              <p className="text-sm text-slate-800"><b className="text-slate-950">{row.by || 'System'}</b> {what[row.kind]}: <b className="break-words">{row.name}</b></p>
              {row.old_name && <p className="text-xs text-slate-500">Purana naam: {row.old_name}</p>}
              <p className="text-xs text-slate-500">{row.root_name} · {whenText(row.at)}</p>
            </div>
            <Link to={historyLink(state.modules?.[row.kind] || 'uploaded_files', row.record_id)} data-testid={`drive-activity-history-${row.id}`}
              className="shrink-0 rounded-full border border-slate-300 px-3 py-1 text-xs font-bold text-slate-700 transition-colors hover:bg-slate-50">Poori history</Link>
          </li>
        );
      })}
    </ol>
  );
};
