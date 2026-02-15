import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { paymentAPI, partyAPI, bankAPI, billAPI } from '../services/api';
import { 
  ArrowLeft, Save, Loader2, CreditCard, Banknote
} from 'lucide-react';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Switch } from '../components/ui/switch';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import { toast } from 'sonner';

const PaymentFormPage = () => {
  const navigate = useNavigate();
  const { sites } = useSite();
  const [loading, setLoading] = useState(false);
  const [parties, setParties] = useState([]);
  const [banks, setBanks] = useState([]);
  const [pendingBills, setPendingBills] = useState([]);
  
  const [formData, setFormData] = useState({
    payment_date: new Date().toISOString().split('T')[0],
    payment_type: 'supplier_payment',
    site_id: '',
    party_id: '',
    party_type: 'supplier',
    bank_account_id: '',
    is_cash: false,
    amount: 0,
    reference_no: '',
    bill_references: [],
    remarks: ''
  });

  useEffect(() => {
    loadInitialData();
  }, []);

  const loadInitialData = async () => {
    try {
      const [partiesRes, banksRes] = await Promise.all([
        partyAPI.getParties('supplier'),
        bankAPI.getBankAccounts()
      ]);
      setParties(partiesRes.data.parties || []);
      setBanks(banksRes.data.bank_accounts || []);
    } catch (error) {
      console.error('Failed to load data:', error);
    }
  };

  const handlePaymentTypeChange = (type) => {
    const partyTypeMap = {
      'supplier_payment': 'supplier',
      'subcontractor_payment': 'subcontractor',
      'labour_payment': 'labour_contractor',
      'staff_salary': 'staff',
      'staff_advance': 'staff',
      'staff_reimbursement': 'staff'
    };
    const partyType = partyTypeMap[type] || 'supplier';
    setFormData({ ...formData, payment_type: type, party_type: partyType, party_id: '' });
    partyAPI.getParties(partyType).then(res => setParties(res.data.parties || []));
  };

  const handlePartyChange = async (partyId) => {
    setFormData({ ...formData, party_id: partyId });
    // Load pending bills for this party
    try {
      const response = await billAPI.getBills({ party_id: partyId, limit: 100 });
      setPendingBills(response.data.bills || []);
    } catch (error) {
      console.error('Failed to load bills:', error);
    }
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
    if (!formData.is_cash && !formData.bank_account_id) {
      toast.error('Please select a bank account or mark as cash');
      return;
    }
    if (formData.amount <= 0) {
      toast.error('Please enter a valid amount');
      return;
    }
    
    setLoading(true);
    try {
      await paymentAPI.createPayment(formData);
      toast.success('Payment created successfully!');
      navigate('/payments');
    } catch (error) {
      const message = error.response?.data?.detail || 'Failed to create payment';
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6 animate-slide-in max-w-3xl">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button variant="ghost" onClick={() => navigate('/payments')} data-testid="back-btn">
          <ArrowLeft className="w-5 h-5" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-slate-800">New Payment</h1>
          <p className="text-slate-500">Create a payment voucher</p>
        </div>
      </div>

      {/* Form */}
      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Payment Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label>Payment Type *</Label>
              <Select value={formData.payment_type} onValueChange={handlePaymentTypeChange}>
                <SelectTrigger data-testid="payment-type">
                  <SelectValue placeholder="Select type" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="supplier_payment">Supplier Payment</SelectItem>
                  <SelectItem value="subcontractor_payment">Subcontractor Payment</SelectItem>
                  <SelectItem value="labour_payment">Labour Payment</SelectItem>
                  <SelectItem value="staff_salary">Staff Salary</SelectItem>
                  <SelectItem value="staff_advance">Staff Advance</SelectItem>
                  <SelectItem value="staff_reimbursement">Staff Reimbursement</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label>Payment Date *</Label>
              <Input
                type="date"
                value={formData.payment_date}
                onChange={(e) => setFormData({ ...formData, payment_date: e.target.value })}
                className="input-glossy"
                required
                data-testid="payment-date"
              />
            </div>

            <div className="space-y-2">
              <Label>Site *</Label>
              <Select value={formData.site_id} onValueChange={(v) => setFormData({ ...formData, site_id: v })}>
                <SelectTrigger data-testid="payment-site">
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
              <Select value={formData.party_id} onValueChange={handlePartyChange}>
                <SelectTrigger data-testid="payment-party">
                  <SelectValue placeholder="Select party" />
                </SelectTrigger>
                <SelectContent>
                  {parties.map(party => (
                    <SelectItem key={party.id} value={party.id}>{party.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
        </div>

        {/* Payment Mode */}
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Payment Mode</h2>
          
          <div className="flex items-center justify-between p-4 bg-slate-50 rounded-xl mb-4">
            <div className="flex items-center gap-3">
              <Banknote className={`w-5 h-5 ${formData.is_cash ? 'text-emerald-600' : 'text-slate-400'}`} />
              <div>
                <p className="font-medium text-slate-800">Cash Payment</p>
                <p className="text-sm text-slate-500">Mark if paying in cash</p>
              </div>
            </div>
            <Switch
              checked={formData.is_cash}
              onCheckedChange={(v) => setFormData({ ...formData, is_cash: v, bank_account_id: v ? '' : formData.bank_account_id })}
              data-testid="is-cash-switch"
            />
          </div>

          {!formData.is_cash && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div className="space-y-2">
                <Label>Bank Account *</Label>
                <Select value={formData.bank_account_id} onValueChange={(v) => setFormData({ ...formData, bank_account_id: v })}>
                  <SelectTrigger data-testid="payment-bank">
                    <SelectValue placeholder="Select bank" />
                  </SelectTrigger>
                  <SelectContent>
                    {banks.map(bank => (
                      <SelectItem key={bank.id} value={bank.id}>
                        {bank.bank_name} - {bank.account_no.slice(-4)}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label>Reference No (Cheque/NEFT)</Label>
                <Input
                  value={formData.reference_no}
                  onChange={(e) => setFormData({ ...formData, reference_no: e.target.value })}
                  placeholder="e.g., CHQ123456"
                  className="input-glossy"
                  data-testid="payment-reference"
                />
              </div>
            </div>
          )}
        </div>

        {/* Amount */}
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Amount</h2>
          <div className="max-w-sm">
            <Label>Payment Amount *</Label>
            <div className="relative mt-2">
              <span className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500 font-medium">₹</span>
              <Input
                type="number"
                step="0.01"
                value={formData.amount}
                onChange={(e) => setFormData({ ...formData, amount: parseFloat(e.target.value) || 0 })}
                className="input-glossy pl-8 text-2xl h-14 font-bold"
                required
                data-testid="payment-amount"
              />
            </div>
          </div>

          {/* Pending Bills Reference */}
          {pendingBills.length > 0 && (
            <div className="mt-6 pt-4 border-t border-slate-200">
              <p className="text-sm font-medium text-slate-700 mb-3">Pending Bills for this Party</p>
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {pendingBills.slice(0, 5).map(bill => (
                  <div key={bill.id} className="flex items-center justify-between p-2 bg-slate-50 rounded-lg text-sm">
                    <span className="font-medium">{bill.bill_no}</span>
                    <span className="text-slate-600">₹{bill.total_amount?.toLocaleString('en-IN')}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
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
            data-testid="payment-remarks"
          />
        </div>

        {/* Actions */}
        <div className="flex items-center justify-end gap-4">
          <Button type="button" variant="outline" onClick={() => navigate('/payments')}>
            Cancel
          </Button>
          <Button type="submit" className="btn-glossy-primary" disabled={loading} data-testid="submit-payment-btn">
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <><Save className="w-5 h-5 mr-2" />Create Payment</>}
          </Button>
        </div>
      </form>
    </div>
  );
};

export default PaymentFormPage;
