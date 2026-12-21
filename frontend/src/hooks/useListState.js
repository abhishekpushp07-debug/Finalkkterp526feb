// A list keeps its filters across a trip to an entry and back: Back (POP) restores them, unless the link carries its own ?filters.
import { useEffect, useState } from 'react';
import { useNavigationType } from 'react-router-dom';

const key = name => `sp-list:${name}`;
const saved = name => { try { return JSON.parse(sessionStorage.getItem(key(name)) || 'null'); } catch { return null; } };

export const useListState = (name, initial) => {
  const back = useNavigationType() === 'POP' && !window.location.search;
  const [value, setValue] = useState(() => { const fresh = initial(); const old = back && saved(name); return old ? { ...fresh, ...old } : fresh; });
  useEffect(() => { try { sessionStorage.setItem(key(name), JSON.stringify(value)); } catch { /* storage off: the list just starts fresh */ } }, [name, value]);
  return [value, setValue];
};

// An entry page's Back: to the list (or page) it was opened from, as it was; a fresh tab goes to the list.
export const goBack = (navigate, list) => (window.history.state?.idx > 0 ? navigate(-1) : navigate(list));
