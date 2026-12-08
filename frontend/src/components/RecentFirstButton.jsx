import React from 'react';
import { ArrowUpDown } from 'lucide-react';

// One button for every list: pressed = newest entry on top; pressed again = the old order.
export const RecentFirstButton = ({ on, onToggle, testId = 'recent-first-toggle', className = '' }) => (
  <button type="button" onClick={onToggle} aria-pressed={on} data-state={on ? 'on' : 'off'} data-testid={testId}
    title={on ? 'Sabse nayi entry upar hai. Dobara dabane par purana kram.' : 'Dabane par sabse nayi entry upar aayegi.'}
    className={`inline-flex h-8 shrink-0 items-center gap-1.5 rounded-full border px-3 text-xs font-semibold transition-colors ${on ? 'border-slate-900 bg-slate-900 text-white hover:bg-slate-700' : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'} ${className}`}>
    <ArrowUpDown className="h-3.5 w-3.5" />Recent First
  </button>
);
