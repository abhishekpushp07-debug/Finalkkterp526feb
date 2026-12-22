// The browser tab names the open page ("Parties · SitePe"), so several open tabs are told apart.
import { useEffect } from 'react';

export const usePageTitle = (items, pathname) => {
  const label = items.filter(i => i.path && (pathname === i.path || pathname.startsWith(`${i.path}/`)))
    .sort((a, b) => b.path.length - a.path.length)[0]?.label;
  useEffect(() => { document.title = label ? `${label} · SitePe` : 'SitePe'; }, [label]);
};
