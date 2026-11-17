import { useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';

// Opens the report named by `?open=` once the page's catalog is ready, then clears it (deep links from the Finance section).
export const useOpenParam = (ready, open) => {
  const [params, setParams] = useSearchParams();
  const id = params.get('open');
  useEffect(() => {
    if (!ready || !id) return;
    open(id);
    setParams({}, { replace: true });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready, id]);
};
