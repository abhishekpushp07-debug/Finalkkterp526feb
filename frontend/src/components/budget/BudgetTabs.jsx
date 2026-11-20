import React from 'react';
import { CalendarDays, CalendarRange, Sparkles } from 'lucide-react';

const TABS = [
  { key: 'month', label: 'Mahine ka budget', icon: CalendarDays },
  { key: 'range', label: 'Date range report', icon: CalendarRange },
  { key: 'special', label: 'Special Expense', icon: Sparkles },
];

export const BudgetTabs = ({ view, onView }) => (
  <div role="tablist" className="flex flex-wrap gap-2 rounded-2xl border border-slate-200 bg-white p-1.5" data-testid="budget-tabs">
    {TABS.map(tab => (
      <button key={tab.key} type="button" role="tab" aria-selected={view === tab.key} onClick={() => onView(tab.key)} data-testid={`budget-tab-${tab.key}`}
        className={`flex flex-1 items-center justify-center gap-2 whitespace-nowrap rounded-xl px-4 py-2.5 text-sm font-bold transition-colors duration-150 ${view === tab.key ? (tab.key === 'special' ? 'bg-amber-500 text-white' : 'bg-slate-900 text-white') : 'text-slate-600 hover:bg-slate-100'}`}>
        <tab.icon className="h-4 w-4" />{tab.label}
      </button>
    ))}
  </div>
);
