import React from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { ScopedControl } from '../access/ScopedControl';
import { Button } from '../ui/button';

// Page x of y with Previous / Next, for lists the server pages (every row stays reachable from its own list).
export const ListPager = ({ page, pages, onPage, testId }) => pages > 1 ? (
  <nav className="flex items-center justify-end gap-3 px-3 py-2" aria-label="List pages" data-testid={testId}>
    <ScopedControl as={Button} policy={{ action: 'local' }} type="button" variant="outline" size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)} data-testid={`${testId}-previous`}><ChevronLeft className="w-4 h-4 mr-1" />Previous</ScopedControl>
    <span className="text-xs text-slate-600" data-testid={`${testId}-label`}>Page {page} of {pages}</span>
    <ScopedControl as={Button} policy={{ action: 'local' }} type="button" variant="outline" size="sm" disabled={page >= pages} onClick={() => onPage(page + 1)} data-testid={`${testId}-next`}>Next<ChevronRight className="w-4 h-4 ml-1" /></ScopedControl>
  </nav>
) : null;
