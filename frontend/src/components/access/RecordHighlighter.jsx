// After "Go to list" / "Show in list" in a History window: finds that record on the list, scrolls to it and lights it up.
import { useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { toast } from 'sonner';

const onScreen = el => el.getClientRects().length > 0 && !el.closest('[role="dialog"]');
const findRow = id => {
  const hit = [...document.querySelectorAll(`[data-testid$="-${id}"], [data-record-id="${id}"]`)].find(onScreen);
  return hit && (hit.closest('tr, li, [data-testid*="-card-"], [data-testid*="-row-"]') || hit);
};

export const RecordHighlighter = () => {
  const [params, setParams] = useSearchParams();
  const id = params.get('highlight');
  const gone = params.get('gone') === '1';
  useEffect(() => {
    if (!id || !/^[\w-]{6,64}$/.test(id)) return undefined;
    let tries = 0;
    let timer;
    const done = () => setParams(p => { const next = new URLSearchParams(p); next.delete('highlight'); next.delete('gone'); return next; }, { replace: true });
    const look = () => {
      const row = findRow(id);
      if (row) {
        row.scrollIntoView({ block: row.getBoundingClientRect().height > window.innerHeight * 0.7 ? 'start' : 'center', behavior: 'smooth' });
        row.classList.add('record-highlight');
        setTimeout(() => row.classList.remove('record-highlight'), 4500);
        done();
        return;
      }
      tries += 1;
      if (tries < (gone ? 4 : 40)) { timer = setTimeout(look, 250); return; }
      toast.info(gone ? 'This record was deleted, so it is not in the list now. Its History keeps everything.'
        : 'This record is not in the list on screen. It may be on another page, or hidden by a filter.', { id: 'record-highlight' });
      done();
    };
    timer = setTimeout(look, 250);
    return () => clearTimeout(timer);
  }, [id, gone]); // eslint-disable-line react-hooks/exhaustive-deps
  return null;
};
