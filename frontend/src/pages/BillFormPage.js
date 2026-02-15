import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { billAPI, partyAPI, siteAPI } from '../services/api';
import { 
  ArrowLeft, Plus, Trash2, Save, Loader2
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import { toast } from 'sonner';

const BillFormPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [loading, setLoading] = useState(false);
  const [parties, setParties] = useState([]);
  
  const [formData, setFormData] = useState({
    bill_date: new Date().toISOString().split('T')[0],
    bill_type: 'supplier_bill',
    site_id: '',
    party_id: '',
    party_type: 'supplier',
    due_date: '',
    remarks: '',
    line_items: [
      { item_name: '', description: '', unit: 'nos', quantity: 1, rate: 0, amount: 0, tax_percent: 0, tax_amount: 0, total_amount: 0 }
    ]
  });

  useEffect(() => {
    loadParties('supplier');
  }, []);

  const loadParties = async (type) => {
    try {
      const response = await partyAPI.getParties(type);
      setParties(response.data.parties || []);
    } catch (error) {
      console.error('Failed to load parties:', error);
    }
  };

  const handleBillTypeChange = (type) => {
    const partyTypeMap = {
      'supplier_bill': 'supplier',
      'subcontractor_bill': 'subcontractor',
      'labour_bill': 'labour_contractor',
      'staff_claim': 'staff',
      'office_expense': 'supplier'
    };
    const partyType = partyTypeMap[type] || 'supplier';
    setFormData({ ...formData, bill_type: type, party_type: partyType, party_id: '' });
    loadParties(partyType);
  };

  const handleLineChange = (index, field, value) => {
    const newLines = [...formData.line_items];
    newLines[index][field] = value;
    
    // Auto-calculate amounts
    if (field === 'quantity' || field === 'rate' || field === 'tax_percent') {
      const qty = parseFloat(newLines[index].quantity) || 0;
      const rate = parseFloat(newLines[index].rate) || 0;
      const taxPercent = parseFloat(newLines[index].tax_percent) || 0;
      const amount = qty * rate;
      const taxAmount = (amount * taxPercent) / 100;
      newLines[index].amount = amount;
      newLines[index].tax_amount = taxAmount;
      newLines[index].total_amount = amount + taxAmount;
    }
    
    setFormData({ ...formData, line_items: newLines });
  };

  const addLine = () => {
    setFormData({
      ...formData,
      line_items: [
        ...formData.line_items,
        { item_name: '', description: '', unit: 'nos', quantity: 1, rate: 0, amount: 0, tax_percent: 0, tax_amount: 0, total_amount: 0 }
      ]
    });
  };

  const removeLine = (index) => {
    if (formData.line_items.length > 1) {
      const newLines = formData.line_items.filter((_, i) => i !== index);
      setFormData({ ...formData, line_items: newLines });
    }
  };

  const calculateTotals = () => {
    const subtotal = formData.line_items.reduce((sum, line) => sum + (parseFloat(line.amount) || 0), 0);
    const taxAmount = formData.line_items.reduce((sum, line) => sum + (parseFloat(line.tax_amount) || 0), 0);
    const total = subtotal + taxAmount;
    return { subtotal, taxAmount, total };
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!formData.site_id) {
      toast.error('Please select a site');
      return;
    }
    if (!formData.party_id) {
      toast.error('Please select a party');
      return;
    }
    
    const totals = calculateTotals();
    setLoading(true);
    
    try {
      await billAPI.createBill({
        ...formData,
        subtotal: totals.subtotal,
        tax_amount: totals.taxAmount,
        total_amount: totals.total
      });
      toast.success('Bill created successfully!');
      navigate('/bills');
    } catch (error) {
      const message = error.response?.data?.detail || 'Failed to create bill';
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  const totals = calculateTotals();

  return (
    <div className="space-y-6 animate-slide-in max-w-4xl">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/bills')} data-testid="back-btn">
          <ArrowLeft className="w-5 h-5" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-slate-800">New Bill</h1>
          <p className="text-slate-500">Create a new bill entry</p>
        </div>
      </div>

      {/* Form */}
      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Bill Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label>Bill Type *</Label>
              <Select value={formData.bill_type} onValueChange={handleBillTypeChange}>
                <SelectTrigger data-testid="bill-type">
                  <SelectValue placeholder="Select type" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="supplier_bill">Supplier Bill</SelectItem>
                  <SelectItem value="subcontractor_bill">Subcontractor Bill</SelectItem>
                  <SelectItem value="labour_bill">Labour Bill</SelectItem>
                  <SelectItem value="staff_claim">Staff Claim</SelectItem>
                  <SelectItem value="office_expense">Office Expense</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Bill Date *</Label>
              <Input
                type="date"
                value={formData.bill_date}
                onChange={(e) => setFormData({ ...formData, bill_date: e.target.value })}
                className="input-glossy"
                required
                data-testid="bill-date"
              />
            </div>

            <div className="space-y-2">
              <Label>Site *</Label>
              <Select value={formData.site_id} onValueChange={(v) => setFormData({ ...formData, site_id: v })}>
                <SelectTrigger data-testid="bill-site">
                  <SelectValue placeholder="Select site" />
                </SelectTrigger>
                <SelectContent>
                  {sites.map(site => (
                    <SelectItem key={site.id} value={site.id}>{site.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Party *</Label>
              <Select value={formData.party_id} onValueChange={(v) => setFormData({ ...formData, party_id: v })}>
                <SelectTrigger data-testid="bill-party">
                  <SelectValue placeholder="Select party" />
                </SelectTrigger>
                <SelectContent>
                  {parties.map(party => (
                    <SelectItem key={party.id} value={party.id}>{party.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Due Date</Label>
              <Input
                type="date"
                value={formData.due_date}
                onChange={(e) => setFormData({ ...formData, due_date: e.target.value })}
                className="input-glossy"
                data-testid="bill-due-date"
              />
            </div>
          </div>
        </div>

        {/* Line Items */}
        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-slate-800">Line Items</h2>
            <Button type="button" variant="outline" size="sm" onClick={addLine} data-testid="add-line-btn">
              <Plus className="w-4 h-4 mr-2" />
              Add Item
            </Button>
          </div>

          <div className="space-y-4">
            {formData.line_items.map((line, index) => (
              <div key={index} className="p-4 bg-slate-50 rounded-xl space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-6 gap-4">
                  <div className="md:col-span-2 space-y-2">
                    <Label>Item/Description *</Label>
                    <Input
                      value={line.item_name}
                      onChange={(e) => handleLineChange(index, 'item_name', e.target.value)}
                      placeholder="Item name"
                      required
                      data-testid={`line-item-${index}`}
                    />
                  </div>
                  
                  <div className="space-y-2">
                    <Label>Unit</Label>
                    <Input
                      value={line.unit}
                      onChange={(e) => handleLineChange(index, 'unit', e.target.value)}
                      placeholder="nos"
                    />
                  </div>

                  <div className="space-y-2">
                    <Label>Quantity</Label>
                    <Input
                      type="number"
                      step="0.01"
                      value={line.quantity}
                      onChange={(e) => handleLineChange(index, 'quantity', e.target.value)}
                      data-testid={`line-qty-${index}`}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label>Rate</Label>
                    <Input
                      type="number"
                      step="0.01"
                      value={line.rate}
                      onChange={(e) => handleLineChange(index, 'rate', e.target.value)}
                      data-testid={`line-rate-${index}`}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label>Tax %</Label>
                    <Input
                      type="number"
                      step="0.01"
                      value={line.tax_percent}
                      onChange={(e) => handleLineChange(index, 'tax_percent', e.target.value)}
                    />
                  </div>
                </div>

                <div className="flex items-center justify-between pt-2">
                  <span className="text-sm text-slate-500">
                    Amount: ₹{line.amount.toLocaleString('en-IN')} + Tax: ₹{line.tax_amount.toLocaleString('en-IN')}
                  </span>
                  <div className="flex items-center gap-4">
                    <span className="text-lg font-semibold text-slate-800">
                      ₹{line.total_amount.toLocaleString('en-IN')}
                    </span>
                    {formData.line_items.length > 1 && (
                      <Button type="button" variant="ghost" size="sm" onClick={() => removeLine(index)} className="text-red-500">
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="mt-6 pt-4 border-t border-slate-200">
            <div className="flex justify-end">
              <div className="w-64 space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-slate-500">Subtotal</span>
                  <span className="font-medium">₹{totals.subtotal.toLocaleString('en-IN')}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-slate-500">Tax</span>
                  <span className="font-medium">₹{totals.taxAmount.toLocaleString('en-IN')}</span>
                </div>
                <div className="flex justify-between text-lg font-bold pt-2 border-t">
                  <span>Total</span>
                  <span className="text-pink-600">₹{totals.total.toLocaleString('en-IN')}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Remarks */}
        <div className="glass-card p-6">
          <Label>Remarks</Label>
          <Textarea
            value={formData.remarks}
            onChange={(e) => setFormData({ ...formData, remarks: e.target.value })}
            placeholder="Any additional notes..."
            rows={3}
            className="mt-2"
            data-testid="bill-remarks"
          />
        </div>

        {/* Actions */}
        <div className="flex items-center justify-end gap-4">
          <Button type="button" variant="outline" onClick={() => navigate('/bills')}>
            Cancel
          </Button>
          <Button type="submit" className="btn-glossy-secondary" disabled={loading} data-testid="submit-bill-btn">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Save className="w-5 h-5 mr-2" />Create Bill</>}
          </Button>
        </div>
      </form>
    </div>
  );
};

export default BillFormPage;
