import { useCallback, useEffect, useRef, useState } from 'react';
import { toast } from 'sonner';
import { errorMessage } from '../services/fileDownload';
import { RAW_LIMIT, listDocuments, removeDocument, uploadDocument } from '../services/documentPipeline';

let seq = 0;
export const DOCS_EVENT = 'entry-documents-changed';

const runPool = async (items, limit, worker) => {
  const queue = [...items];
  await Promise.all(Array.from({ length: Math.min(limit, queue.length) }, async () => {
    while (queue.length) await worker(queue.shift());
  }));
};

export function useEntryDocuments(module, entityId, onChange) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [queue, setQueue] = useState([]);
  const changed = useRef(onChange);
  changed.current = onChange;

  const self = useRef(`d${seq += 1}`);
  const load = useCallback(async (announce = false) => {
    if (!entityId) return;
    try {
      const next = await listDocuments(module, entityId);
      setData(next); setError('');
      // Other views of the same entry (header heart, list badge, inline card) refresh from this.
      if (announce) window.dispatchEvent(new CustomEvent(DOCS_EVENT, { detail: { module, entityId, count: next.count, from: self.current } }));
    } catch (e) { setError(await errorMessage(e, 'Photos could not be loaded')); }
  }, [module, entityId]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => {
    const sync = e => { const d = e.detail; if (d.module === module && d.entityId === entityId && d.from !== self.current) load(); };
    window.addEventListener(DOCS_EVENT, sync);
    return () => window.removeEventListener(DOCS_EVENT, sync);
  }, [module, entityId, load]);

  const patch = useCallback((key, values) => setQueue(q => q.map(item => (item.key === key ? { ...item, ...values } : item))), []);

  const runOne = useCallback(async item => {
    patch(item.key, { stage: 'preparing', pct: 2, error: '' });
    try {
      const result = await uploadDocument({ module, entityId, file: item.file, onProgress: p => patch(item.key, p) });
      patch(item.key, { stage: result.duplicate ? 'duplicate' : 'done', pct: 100 });
      return result.duplicate ? 'duplicate' : 'saved';
    } catch (e) {
      patch(item.key, { stage: 'failed', error: e?.response ? await errorMessage(e, 'Upload failed') : (e?.message || 'Upload failed — check the internet and retry') });
      return false;
    }
  }, [module, entityId, patch]);

  const finish = useCallback(async () => {
    await load(true);
    changed.current?.();
    setTimeout(() => setQueue(q => q.filter(i => {
      const keep = !['done', 'duplicate'].includes(i.stage);
      if (!keep && i.preview) URL.revokeObjectURL(i.preview);
      return keep;
    })), 2200);
  }, [load]);

  const addFiles = useCallback(async list => {
    const picked = Array.from(list || []).filter(file => {
      if (file.size > RAW_LIMIT) { toast.error(`${file.name}: file is too large`); return false; }
      return true;
    });
    if (!picked.length) return;
    const items = picked.map(file => ({ key: `u${seq += 1}`, file, name: file.name, stage: 'waiting', pct: 0,
      preview: file.type.startsWith('image/') ? URL.createObjectURL(file) : null }));
    setQueue(q => [...q, ...items]);
    const tally = { saved: 0, duplicate: 0 };
    await runPool(items, 3, async item => { const outcome = await runOne(item); if (outcome) tally[outcome] += 1; });
    if (tally.saved) toast.success(`${tally.saved} file${tally.saved === 1 ? '' : 's'} saved`);
    if (tally.duplicate) toast.info(`${tally.duplicate} file${tally.duplicate === 1 ? ' was' : 's were'} already attached`);
    await finish();
  }, [runOne, finish]);

  const retry = useCallback(async item => { if (await runOne(item)) await finish(); }, [runOne, finish]);

  const dismiss = useCallback(key => setQueue(q => q.filter(i => {
    if (i.key === key && i.preview) URL.revokeObjectURL(i.preview);
    return i.key !== key;
  })), []);

  const remove = useCallback(async file => {
    try {
      await removeDocument(module, entityId, file.id);
      toast.success('Photo removed');
      await load(true);
      changed.current?.();
    } catch (e) { toast.error(await errorMessage(e, 'Photo could not be removed')); }
  }, [module, entityId, load]);

  return { data, error, queue, addFiles, retry, dismiss, remove, reload: load };
}
