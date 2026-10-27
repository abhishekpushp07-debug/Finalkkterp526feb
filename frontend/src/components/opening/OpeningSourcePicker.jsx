import React, { useEffect, useState } from 'react';
import { openingAPI, openingError } from '../../services/openingApi';
import { ScopedControl } from '../access/ScopedControl';
import { Input } from '../ui/input';
import { Button } from '../ui/button';

export const OpeningSourcePicker = ({ kind, value, onSourceSelect, id = 'opening-source' }) => {
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const [data, setData] = useState({ sources: [] });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [selected, setSelected] = useState(null);
  useEffect(() => {
    let active = true;
    if (value) openingAPI.sources({ kind, entity_id: value }).then(r => active && setSelected(r.data.sources[0] || null)).catch(e => active && setError(openingError(e)));
    else setSelected(null);
    return () => { active = false; };
  }, [kind, value]);
  useEffect(() => {
    let active = true;
    setLoading(true);
    const timer = setTimeout(() => openingAPI.sources({ kind, search, page }).then(r => { if (active) { setData(r.data); setError(''); } })
      .catch(e => active && setError(openingError(e))).finally(() => active && setLoading(false)), 250);
    return () => { active = false; clearTimeout(timer); };
  }, [kind, search, page]);
  return <div className="space-y-2 min-w-0">
    <ScopedControl as={Input} policy={{ action: 'local' }} aria-label="Search source" data-testid={`${id}-search`} value={search}
      placeholder="Search source…" onChange={e => { setSearch(e.target.value); setPage(1); }} />
    <ScopedControl as="select" policy={{ action: 'local' }} data-testid={`${id}-select`} className="w-full min-w-0 rounded-md border p-2 bg-white text-sm" value={value || ''}
      disabled={loading} required onChange={e => onSourceSelect(data.sources.find(s => s.id === e.target.value) || null)}>
      <option value="">{loading ? 'Loading…' : 'Select source'}</option>
      {value && selected && !data.sources.some(s => s.id === value) && <option data-testid={`${id}-selected-option`} value={value}>{selected.label}</option>}
      {data.sources.map(s => <option data-testid={`${id}-option-${s.id}`} key={s.id} value={s.id}>{s.label}</option>)}
    </ScopedControl>
    {error && <p role="alert" className="text-red-700 text-sm" data-testid={`${id}-error`}>{error}</p>}
    {(page > 1 || data.has_more) && <div className="flex gap-2">
      <ScopedControl as={Button} type="button" size="sm" variant="outline" policy={{ action: 'local' }} data-testid={`${id}-previous`} disabled={page === 1} onClick={() => setPage(p => p - 1)}>Previous</ScopedControl>
      <ScopedControl as={Button} type="button" size="sm" variant="outline" policy={{ action: 'local' }} data-testid={`${id}-next`} disabled={!data.has_more} onClick={() => setPage(p => p + 1)}>Next</ScopedControl>
    </div>}
  </div>;
};