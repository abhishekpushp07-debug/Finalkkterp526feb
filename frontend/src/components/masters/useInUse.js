// Which rows of a Data Masters tab cannot be deleted now, and why: one read per tab, read again whenever the list reloads.
import { useEffect, useState } from 'react';
import axios from '../../services/managedAxios';

export const useInUse = (path, enabled, rows) => {
  const [inUse, setInUse] = useState({});
  useEffect(() => {
    if (!enabled) return undefined;
    let live = true;
    axios.get(path).then(res => { if (live) setInUse(res.data?.in_use || {}); }).catch(() => { if (live) setInUse({}); });
    return () => { live = false; };
  }, [path, enabled, rows]);
  return inUse;
};
