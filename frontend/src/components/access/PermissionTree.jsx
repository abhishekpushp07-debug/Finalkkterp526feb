import React, { useMemo, useState } from 'react';
import { Input } from '../ui/input';
import { Checkbox } from '../ui/checkbox';

export const PermissionTree = ({ catalogue, selected, inherited = [], onChange, disabled = false, prefix = 'permissions' }) => {
  const [search, setSearch] = useState('');
  const chosen = new Set(selected); const locked = new Set(inherited);
  const filtered = catalogue.filter(p => !p.review_required && `${p.module} ${p.feature} ${p.action}`.replaceAll('_', ' ').toLowerCase().includes(search.toLowerCase()));
  const groups = useMemo(() => {
    const result = {};
    for (const p of filtered) { result[p.module] ||= {}; result[p.module][p.feature] ||= []; result[p.module][p.feature].push(p); }
    return result;
  }, [filtered]);
  const toggle = (keys, yes) => {
    const next = new Set(selected);
    keys.filter(k => !locked.has(k)).forEach(k => yes ? next.add(k) : next.delete(k));
    onChange([...next]);
  };
  const all = filtered.every(p => chosen.has(p.key) || locked.has(p.key));
  return <div className="space-y-3 min-w-0" data-testid={`${prefix}-tree`}>
    <div className="flex gap-3 items-center"><Input placeholder="Find module or action" aria-label="Search permissions" data-testid={`${prefix}-search`} value={search} onChange={e => setSearch(e.target.value)} /><label className="flex gap-2 items-center text-xs shrink-0"><Checkbox disabled={disabled} data-testid={`${prefix}-select-all`} checked={all && filtered.length > 0} onCheckedChange={value => toggle(filtered.map(p => p.key), value)} />Select all</label></div>
    <div className="divide-y border-y">{Object.entries(groups).sort().map(([module, features]) => {
      const keys = Object.values(features).flat().map(p => p.key);
      return <details key={module} className="py-3" open={!!search || undefined}><summary className="font-semibold capitalize cursor-pointer text-sm" data-testid={`${prefix}-module-${module}`}>{module.replaceAll('_', ' ')} <span className="text-xs text-slate-500 ml-2">{keys.filter(k => chosen.has(k) || locked.has(k)).length}/{keys.length}</span></summary>
        <div className="space-y-3 mt-3"><label className="flex gap-2 text-xs items-center"><Checkbox disabled={disabled} data-testid={`${prefix}-all-${module}`} checked={keys.every(k => chosen.has(k) || locked.has(k))} onCheckedChange={v => toggle(keys, v)} />All {module} permissions</label>
          {Object.entries(features).sort().map(([feature, actions]) => <div className="grid md:grid-cols-[minmax(120px,1fr)_3fr] gap-2 border-l-2 pl-3" key={feature}><p className="text-sm capitalize break-words">{feature.replaceAll('_', ' ')}</p><div className="flex flex-wrap gap-x-4 gap-y-2">{actions.sort((a,b) => a.action.localeCompare(b.action)).map(p => <label key={p.key} className={`flex items-center gap-1.5 text-xs capitalize ${locked.has(p.key) ? 'text-teal-700' : ''}`}><Checkbox disabled={disabled || locked.has(p.key)} checked={chosen.has(p.key) || locked.has(p.key)} onCheckedChange={v => toggle([p.key], v)} data-testid={`${prefix}-${p.key.replaceAll('.', '-')}`} />{p.action}{locked.has(p.key) ? ' · role' : ''}</label>)}</div></div>)}
        </div>
      </details>;
    })}</div>
    {!filtered.length && <p className="text-sm text-slate-500" data-testid={`${prefix}-empty`}>No matching permissions</p>}
  </div>;
};