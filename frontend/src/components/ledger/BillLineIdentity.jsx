import React from 'react';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { SmartItemSelector, SmartUnitSelector } from '../SmartSelectors';
import { ScopedControl } from '../access/ScopedControl';
import { KindBadge, OUTSIDE_LINE_TEXT } from '../masters/ItemIdentity';

// One list for a bill line: every item of the party's categories (all items while no party is chosen yet).
// A material item keeps stock, a service item does not. An old service line saved as free text (no item) stays editable as text.
export const BillLineIdentity = ({ line, index, partyId, siteId, categoryId, refreshKey, onNeedCategories, onChange, onItem, outside = false }) => {
  const legacyText = !line.item_id && Boolean(line.legacy_text);
  return <>
    <div className="md:col-span-6 space-y-2 min-w-0">
      <div className="flex items-center justify-between gap-2">
        <Label htmlFor={`line-service-${index}`}>Item / Service *</Label>
        {line.item_id && <KindBadge kind={line.track_inventory === false ? 'service' : 'material'} />}
      </div>
      {legacyText
        ? <ScopedControl as={Input} policy={{ action: 'local' }} id={`line-service-${index}`} data-testid={`line-service-${index}`} value={line.item_name} required
            onChange={event => onChange('item_name', event.target.value)} placeholder="Work description" />
        : <ScopedControl as={SmartItemSelector} policy={{ action: 'local' }} value={line.item_id} initialLabel={line.item_name}
            onChange={id => onChange('item_id', id)} onItemSelect={onItem} categoryId={categoryId || undefined}
            refreshKey={refreshKey} onNeedCategories={onNeedCategories}
            placeholder="Item ya service chuniye..."
            supplierId={partyId} siteId={siteId} testId={`line-item-${index}`} />}
      {outside && <p className="text-xs font-semibold text-red-700" data-testid={`line-outside-${index}`}>{OUTSIDE_LINE_TEXT}</p>}
    </div>
    <div className="md:col-span-2 space-y-2 min-w-0">
      <Label>Unit</Label>
      {legacyText
        ? <ScopedControl as={Input} policy={{ action: 'local' }} value={line.unit} data-testid={`line-unit-${index}`} onChange={event => onChange('unit', event.target.value)} placeholder="e.g. job" />
        : <ScopedControl as={SmartUnitSelector} policy={{ action: 'local' }} value={line.unit} onChange={value => onChange('unit', value)} itemId={line.item_id} strict testId={`line-unit-${index}`} />}
    </div>
  </>;
};
