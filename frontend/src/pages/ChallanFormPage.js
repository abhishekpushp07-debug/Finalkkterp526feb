import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite } from '../context/SiteContext';
import { useAuth } from '../context/AuthContext';
import { challanAPI, partyAPI, itemAPI } from '../services/api';
import { 
  ArrowLeft, Plus, Trash2, Save, Loader2, AlertCircle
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

const ChallanFormPage = () => {
  const navigate = useNavigate();
  const { selectedSite } = useSite();
  const { hasPermission } = useAuth();
  const [loading, setLoading] = useState(false);
  const [parties, setParties] = useState([]);
  const [items, setItems] = useState([]);
  
  const [formData, setFormData] = useState({
    challan_date: new Date().toISOString().split('T')[0],
    site_id: selectedSite?.id || '',
    party_id: '',
    party_type: 'supplier',
    vehicle_no: '',
    remarks: '',
    line_items: [
      { item_id: '', item_name: '', unit: 'nos', quantity: 0, rate: 0, amount: 0, remarks: '' }
    ]
  });

  useEffect(() => {
    if (selectedSite) {
      setFormData(prev => ({ ...prev, site_id: selectedSite.id }));
    }
    loadMasters();
  }, [selectedSite]);

  const loadMasters = async () => {
    try {
      const [partiesRes, itemsRes] = await Promise.all([
        partyAPI.getParties('supplier'),
        itemAPI.getItems()
      ]);
      setParties(partiesRes.data.parties || []);
      setItems(itemsRes.data.items || []);
    } catch (error) {
      console.error('Failed to load masters:', error);
    }
  };

  const handleLineChange = (index, field, value) => {
    const newLines = [...formData.line_items];
    newLines[index][field] = value;
    
    // Auto-calculate amount
    if (field === 'quantity' || field === 'rate') {
      newLines[index].amount = (parseFloat(newLines[index].quantity) || 0) * (parseFloat(newLines[index].rate) || 0);
    }
    
    // If item selected, populate item details
    if (field === 'item_id' && value) {
      const item = items.find(i => i.id === value);
      if (item) {
        newLines[index].item_name = item.name;
        newLines[index].unit = item.unit;
      }
    }
    
    setFormData({ ...formData, line_items: newLines });
  };

  const addLine = () => {
    setFormData({
      ...formData,
      line_items: [
        ...formData.line_items,
        { item_id: '', item_name: '', unit: 'nos', quantity: 0, rate: 0, amount: 0, remarks: '' }
      ]
    });
  };

  const removeLine = (index) => {
    if (formData.line_items.length > 1) {
      const newLines = formData.line_items.filter((_, i) => i !== index);
      setFormData({ ...formData, line_items: newLines });
    }
  };

  const calculateTotal = () => {
    return formData.line_items.reduce((sum, line) => sum + (parseFloat(line.amount) || 0), 0);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!selectedSite) {
      toast.error('Please select a site first');
      return;
    }
    
    setLoading(true);
    try {
      await challanAPI.createChallan(formData);
      toast.success('Challan created successfully!');
      navigate('/challans');
    } catch (error) {
      const message = error.response?.data?.detail || 'Failed to create challan';
      toast.error(message);
    } finally {
      setLoading(false);
    }
  };

  if (!selectedSite) {
    return (
      <div className="glass-card p-8 text-center">
        <AlertCircle className="w-16 h-16 mx-auto text-yellow-500 mb-4" />
        <h2 className="text-xl font-bold text-slate-800 mb-2">Site Selection Required</h2>
        <p className="text-slate-500 mb-4">Please select a site from the sidebar to create a challan.</p>
        <Button onClick={() => navigate('/challans')} variant="outline">
          Go Back
        </Button>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-slide-in max-w-4xl">
      {/* Header */}
      <div className="flex items-center gap-4">
        <Button 
          variant="ghost" 
          onClick={() => navigate('/challans')}
          data-testid="back-btn"
        >
          <ArrowLeft className="w-5 h-5" />
        </Button>
        <div>
          <h1 className="text-2xl font-bold text-slate-800">New Challan</h1>
          <p className="text-slate-500">Site: {selectedSite.name}</p>
        </div>
      </div>

      {/* Form */}
      <form onSubmit={handleSubmit} className="space-y-6">
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Challan Details</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label htmlFor="challan_date">Challan Date *</Label>
              <Input
                id="challan_date"
                type="date"
                value={formData.challan_date}
                onChange={(e) => setFormData({ ...formData, challan_date: e.target.value })}
                className="input-glossy"
                required
                data-testid="challan-date"
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="party_type">Party Type</Label>
              <Select 
                value={formData.party_type} 
                onValueChange={(value) => {
                  setFormData({ ...formData, party_type: value, party_id: '' });
                  partyAPI.getParties(value).then(res => setParties(res.data.parties || []));
                }}
              >
                <SelectTrigger data-testid="party-type">
                  <SelectValue placeholder="Select type" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="supplier">Supplier</SelectItem>
                  <SelectItem value="subcontractor">Subcontractor</SelectItem>
                  <SelectItem value="labour_contractor">Labour Contractor</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label htmlFor="party_id">Party</Label>
              <Select 
                value={formData.party_id} 
                onValueChange={(value) => setFormData({ ...formData, party_id: value })}
              >
                <SelectTrigger data-testid="party-select">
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
              <Label htmlFor="vehicle_no">Vehicle No</Label>
              <Input
                id="vehicle_no"
                type="text"
                value={formData.vehicle_no}
                onChange={(e) => setFormData({ ...formData, vehicle_no: e.target.value })}
                className="input-glossy"
                placeholder="e.g., MH12AB1234"
                data-testid="vehicle-no"
              />
            </div>
          </div>
        </div>

        {/* Line Items */}
        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-slate-800">Items</h2>
            <Button 
              type="button" 
              variant="outline" 
              size="sm"
              onClick={addLine}
              data-testid="add-line-btn"
            >
              <Plus className="w-4 h-4 mr-2" />
              Add Item
            </Button>
          </div>

          <div className="space-y-4">
            {formData.line_items.map((line, index) => (
              <div key={index} className="p-4 bg-slate-50 rounded-xl space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-6 gap-4">
                  <div className="md:col-span-2 space-y-2">
                    <Label>Item</Label>
                    <Select 
                      value={line.item_id} 
                      onValueChange={(value) => handleLineChange(index, 'item_id', value)}
                    >
                      <SelectTrigger data-testid={`line-item-${index}`}>
                        <SelectValue placeholder="Select item" />
                      </SelectTrigger>
                      <SelectContent>
                        {items.map(item => (
                          <SelectItem key={item.id} value={item.id}>{item.name}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  
                  <div className="space-y-2">
                    <Label>Or Enter Name</Label>
                    <Input
                      value={line.item_name}
                      onChange={(e) => handleLineChange(index, 'item_name', e.target.value)}
                      placeholder="Item name"
                      data-testid={`line-name-${index}`}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label>Unit</Label>
                    <Input
                      value={line.unit}
                      onChange={(e) => handleLineChange(index, 'unit', e.target.value)}
                      placeholder="nos"
                      data-testid={`line-unit-${index}`}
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
                </div>

                <div className="flex items-center justify-between">
                  <Input
                    value={line.remarks}
                    onChange={(e) => handleLineChange(index, 'remarks', e.target.value)}
                    placeholder="Item remarks (optional)"
                    className="max-w-md"
                    data-testid={`line-remarks-${index}`}
                  />
                  <div className="flex items-center gap-4">
                    <span className="text-lg font-semibold text-slate-800">
                      ₹{line.amount.toLocaleString('en-IN')}
                    </span>
                    {formData.line_items.length > 1 && (
                      <Button 
                        type="button" 
                        variant="ghost" 
                        size="sm"
                        onClick={() => removeLine(index)}
                        className="text-red-500 hover:text-red-600"
                        data-testid={`remove-line-${index}`}
                      >
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="mt-6 pt-4 border-t border-slate-200 flex justify-end">
            <div className="text-right">
              <span className="text-slate-500">Total Amount</span>
              <p className="text-2xl font-bold text-slate-800">
                ₹{calculateTotal().toLocaleString('en-IN')}
              </p>
            </div>
          </div>
        </div>

        {/* Remarks */}
        <div className="glass-card p-6">
          <h2 className="text-lg font-semibold text-slate-800 mb-4">Additional Info</h2>
          <div className="space-y-2">
            <Label htmlFor="remarks">Remarks</Label>
            <Textarea
              id="remarks"
              value={formData.remarks}
              onChange={(e) => setFormData({ ...formData, remarks: e.target.value })}
              placeholder="Any additional notes..."
              rows={3}
              data-testid="challan-remarks"
            />
          </div>
        </div>

        {/* Actions */}
        <div className="flex items-center justify-end gap-4">
          <Button 
            type="button" 
            variant="outline"
            onClick={() => navigate('/challans')}
          >
            Cancel
          </Button>
          <Button 
            type="submit" 
            className="btn-glossy-accent"
            disabled={loading}
            data-testid="submit-challan-btn"
          >
            {loading ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              <>
                <Save className="w-5 h-5 mr-2" />
                Submit Challan
              </>
            )}
          </Button>
        </div>
      </form>
    </div>
  );
};

export default ChallanFormPage;
