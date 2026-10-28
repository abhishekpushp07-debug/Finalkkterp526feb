import React from 'react';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { SmartItemSelector, SmartUnitSelector } from '../SmartSelectors';
import { ScopedControl } from '../access/ScopedControl';

export const BillLineIdentity = ({ line, index, partyId, siteId, onChange, onMode, onItem }) => <>
  <div className="md:col-span-2 space-y-2 min-w-0">
    <Label>Line type</Label>
    <ScopedControl as={Select} policy={{ action: 'local' }} value={line.track_inventory === false ? 'service' : 'stock'} onValueChange={value => onMode(value === 'stock')}>
      <SelectTrigger data-testid={`line-kind-${index}`}><SelectValue /></SelectTrigger>
      <SelectContent>
        <SelectItem value="stock" data-testid={`line-kind-stock-${index}`}>Stock item</SelectItem>
        <SelectItem value="service" data-testid={`line-kind-service-${index}`}>Service / work</SelectItem>
      </SelectContent>
    </ScopedControl>
  </div>
  <div className="md:col-span-4 space-y-2 min-w-0">
    <Label htmlFor={`line-service-${index}`}>{line.track_inventory === false ? 'Service / work *' : 'Item *'}</Label>
    {line.track_inventory === false
      ? <ScopedControl as={Input} policy={{ action: 'local' }} id={`line-service-${index}`} data-testid={`line-service-${index}`} value={line.item_name} required
          onChange={event => onChange('item_name', event.target.value)} placeholder="Work description" />
      : <ScopedControl as={SmartItemSelector} policy={{ action: 'local' }} value={line.item_id} initialLabel={line.item_name}
          onChange={id => onChange('item_id', id)} onItemSelect={onItem}
          supplierId={partyId} siteId={siteId} testId={`line-item-${index}`} />}
  </div>
  <div className="md:col-span-2 space-y-2 min-w-0">
    <Label>Unit</Label>
    {line.track_inventory === false
      ? <ScopedControl as={Input} policy={{ action: 'local' }} value={line.unit} data-testid={`line-unit-${index}`} onChange={event => onChange('unit', event.target.value)} placeholder="e.g. job" />
      : <ScopedControl as={SmartUnitSelector} policy={{ action: 'local' }} value={line.unit} onChange={value => onChange('unit', value)} itemId={line.item_id} />}
  </div>
</>;