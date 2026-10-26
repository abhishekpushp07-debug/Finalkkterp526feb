import React from 'react';
import { ServerSelect } from './ServerSelect';
import { Input } from './ui/input';

export const VehicleFuelFields = ({ form, setForm }) => {
  const set = (key, value) => setForm(p => ({ ...p, [key]: value }));
  return <div className="space-y-4 border-y py-5" data-testid="consumption-usage-fields">
    <label className="text-sm block space-y-1">Usage<select className="w-full rounded border bg-white p-2" data-testid="consume-usage-type" value={form.usage_type} onChange={e => setForm(p => ({ ...p, usage_type: e.target.value, vehicle_id: '', meter_reading: null }))}><option value="material">Site material consumption</option><option value="vehicle_fuel">Vehicle fuel issue</option></select></label>
    {form.usage_type === 'vehicle_fuel' && <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
      <label className="text-sm block space-y-1">Vehicle<ServerSelect endpoint="/api/inventory/vehicle-options" responseKey="vehicles" labelKey="vehicle_no" testId="consume-vehicle" value={form.vehicle_id} onValueChange={v => set('vehicle_id', v)} /></label>
      <label className="text-sm block space-y-1">Fuel voucher / reference<Input data-testid="consume-fuel-reference" required maxLength={150} value={form.reference} onChange={e => set('reference', e.target.value)} /></label>
      <label className="text-sm block space-y-1">Meter reading (optional)<Input data-testid="consume-meter-reading" type="number" min="0" step="0.01" value={form.meter_reading ?? ''} onChange={e => set('meter_reading', e.target.value === '' ? null : Number(e.target.value))} /></label>
      <label className="text-sm block space-y-1">Meter unit<select data-testid="consume-meter-unit" className="w-full rounded border bg-white p-2" value={form.meter_unit} onChange={e => set('meter_unit', e.target.value)}><option value="km">Kilometres</option><option value="hours">Engine hours</option></select></label>
    </div>}
  </div>;
};