// "Client company" on the Site / Individual form (Owner / Super Admin only). One client per record; None = our own.
import React from 'react';
import { Label } from '../ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { NONE } from './clientApi';

export const ClientPicker = ({ clients, value, onChange, noneLabel = 'None (apni site)', hint, testId = 'client-picker' }) => (
  <div className="space-y-2" data-testid={`${testId}-field`}>
    <Label>Client company</Label>
    <Select value={value || NONE} onValueChange={onChange}>
      <SelectTrigger data-testid={testId}><SelectValue /></SelectTrigger>
      <SelectContent>
        <SelectItem value={NONE} data-testid={`${testId}-none`}>{noneLabel}</SelectItem>
        {clients.filter(c => c.status === 'active' || c.id === value).map(c => (
          <SelectItem key={c.id} value={c.id} data-testid={`${testId}-option-${c.id}`}>{c.name}{c.status !== 'active' ? ' · Closed' : ''}</SelectItem>
        ))}
      </SelectContent>
    </Select>
    <p className="text-xs text-slate-500">{hint || 'Client Portal me yeh client iska poora purana aur naya data dekhega. Badalne par purane client se turant hat jata hai.'}</p>
  </div>
);

export const ClientFilter = ({ clients, value, onChange, testId = 'client-filter' }) => (
  <Select value={value || 'all'} onValueChange={onChange}>
    <SelectTrigger className="h-9 w-full sm:w-60 text-xs" data-testid={testId}><SelectValue /></SelectTrigger>
    <SelectContent>
      <SelectItem value="all" data-testid={`${testId}-all`}>All · client company</SelectItem>
      <SelectItem value={NONE} data-testid={`${testId}-none`}>None (apni)</SelectItem>
      {clients.map(c => <SelectItem key={c.id} value={c.id} data-testid={`${testId}-option-${c.id}`}>{c.name}</SelectItem>)}
    </SelectContent>
  </Select>
);

export const ClientChip = ({ name, testId }) => (name ? (
  <span className="max-w-[10rem] truncate rounded bg-indigo-50 px-2 py-0.5 text-[11px] font-semibold text-indigo-700" title={`Client: ${name}`} data-testid={testId}>{name}</span>
) : null);
