import { memo } from 'react';

// Draws its children again only when one of `deps` changes, so a 100-row list does not redraw while a filter chip or box changes around it.
const same = (a, b) => a.deps.length === b.deps.length && a.deps.every((d, i) => Object.is(d, b.deps[i]));
export const StableBlock = memo(({ children }) => children, same);
