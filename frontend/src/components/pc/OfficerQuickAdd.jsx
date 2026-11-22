import React, { useEffect, useState } from 'react';
import { Loader2, UserPlus } from 'lucide-react';
import { toast } from 'sonner';
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '../ui/dialog';
import { Input } from '../ui/input';
import { Label } from '../ui/label';
import { Button } from '../ui/button';
import { errText, PC, pcApi } from './pcKit';

// Naya officer jodo / officer badlo: naam zaroori, vibhag aur pad optional.
export const OfficerDialog = ({ open, officer, startName = '', onClose, onSaved }) => {
  const [form, setForm] = useState({ name: '', department: '', designation: '' });
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    if (open) setForm({ name: officer?.name || startName, department: officer?.department || '', designation: officer?.designation || '' });
  }, [open, officer, startName]);
  const set = (key, value) => setForm(f => ({ ...f, [key]: value }));
  const save = async e => {
    e.preventDefault();
    if (!form.name.trim()) { toast.error('Officer ka naam likhiye'); return; }
    setSaving(true);
    try {
      const res = await pcApi.saveOfficer(form, officer?.id);
      toast.success(res.message);
      onSaved(res.officer);
    } catch (err) { toast.error(errText(err, 'Officer save nahi hua')); }
    finally { setSaving(false); }
  };
  return (
    <Dialog open={open} onOpenChange={v => { if (!v) onClose(); }}>
      <DialogContent data-testid="pc-officer-dialog" className="max-w-md" style={{ zIndex: 10060 }} overlayStyle={{ zIndex: 10055 }}>
        <DialogTitle>{officer ? 'Officer badliye' : 'Naya officer jodo'}</DialogTitle>
        <DialogDescription>Yeh naam sirf PC form aur PC reports me aata hai.</DialogDescription>
        <form onSubmit={save} data-access-permission={officer ? PC.edit : PC.create} className="space-y-4" data-testid="pc-officer-form">
          <div className="space-y-1.5"><Label>Naam *</Label>
            <Input value={form.name} maxLength={120} onChange={e => set('name', e.target.value)} placeholder="Jaise: Sharma ji" data-testid="pc-officer-name" autoFocus /></div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5"><Label>Vibhag (optional)</Label>
              <Input value={form.department} maxLength={120} onChange={e => set('department', e.target.value)} placeholder="Jaise: PWD" data-testid="pc-officer-department" /></div>
            <div className="space-y-1.5"><Label>Pad (optional)</Label>
              <Input value={form.designation} maxLength={120} onChange={e => set('designation', e.target.value)} placeholder="Jaise: JE" data-testid="pc-officer-designation" /></div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="outline" onClick={onClose} data-testid="pc-officer-cancel">Cancel</Button>
            <Button type="submit" disabled={saving} className="bg-teal-700 text-white hover:bg-teal-800" data-testid="pc-officer-save">
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <><UserPlus className="mr-2 h-4 w-4" />{officer ? 'Save' : 'Officer jodo'}</>}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
};
