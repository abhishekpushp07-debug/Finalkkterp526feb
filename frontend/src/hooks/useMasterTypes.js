/**
 * FIX CM-C002: Dynamic master type hooks.
 * Replaces hardcoded party types, bill types, and payment types arrays
 * across all pages with centralized, API-backed hooks.
 */
import { useState, useEffect, useCallback } from 'react';
import { partyTypeAPI, billTypeAPI } from '../services/api';
import api from '../services/api';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

// ── Fallback defaults (shown while API loads, or if API fails) ──
const DEFAULT_PARTY_TYPES = [
  { code: 'supplier', label: 'Supplier', is_active: true },
  { code: 'subcontractor', label: 'Subcontractor', is_active: true },
  { code: 'labour_contractor', label: 'Labour Contractor', is_active: true },
  { code: 'staff', label: 'Staff', is_active: true },
  { code: 'lender', label: 'Lender', is_active: true },
  { code: 'client', label: 'Client', is_active: true },
];

const DEFAULT_BILL_TYPES = [
  { code: 'supplier_bill', label: 'Supplier Bill', party_type: 'supplier' },
  { code: 'subcontractor_bill', label: 'Subcontractor Bill', party_type: 'subcontractor' },
  { code: 'labour_bill', label: 'Labour Bill', party_type: 'labour_contractor' },
  { code: 'staff_claim', label: 'Staff Claim', party_type: 'staff' },
  { code: 'office_expense', label: 'Office Expense', party_type: null },
  { code: 'site_transfer_bill', label: 'Site Transfer', party_type: null },
];

const DEFAULT_PAYMENT_TYPES = [
  { code: 'supplier_payment', label: 'Supplier Payment', party_type: 'supplier' },
  { code: 'subcontractor_payment', label: 'Subcontractor Payment', party_type: 'subcontractor' },
  { code: 'labour_payment', label: 'Labour Payment', party_type: 'labour_contractor' },
  { code: 'staff_salary', label: 'Salary', party_type: 'staff' },
  { code: 'staff_advance', label: 'Advance', party_type: 'staff' },
  { code: 'staff_reimbursement', label: 'Reimbursement', party_type: 'staff' },
  { code: 'interest_payment', label: 'Interest', party_type: 'lender' },
  { code: 'loan_repayment', label: 'Loan Repayment', party_type: 'lender' },
];

// Simple in-memory cache to avoid repeated API calls
let _partyTypesCache = null;
let _billTypesCache = null;
let _paymentTypesCache = null;

export function usePartyTypes() {
  const [partyTypes, setPartyTypes] = useState(_partyTypesCache || DEFAULT_PARTY_TYPES);
  const [loading, setLoading] = useState(!_partyTypesCache);

  useEffect(() => {
    if (_partyTypesCache) return;
    partyTypeAPI.list()
      .then(r => {
        const types = (r.data?.party_types || []).map(pt => ({
          code: pt.code, label: pt.label || pt.name || pt.code,
          is_active: pt.is_active !== false, ...pt
        }));
        if (types.length > 0) {
          _partyTypesCache = types;
          setPartyTypes(types);
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const getLabel = useCallback((code) => {
    const found = partyTypes.find(pt => pt.code === code);
    return found?.label || code?.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase()) || '';
  }, [partyTypes]);

  const getColor = useCallback((code) => {
    const colors = { supplier: '#0f766e', subcontractor: '#ea580c', labour_contractor: '#d97706', staff: '#7c3aed', lender: '#ca8a04', client: '#0891b2' };
    return colors[code] || '#475569';
  }, []);

  return { partyTypes, loading, getLabel, getColor };
}

export function useBillTypes() {
  const [billTypes, setBillTypes] = useState(_billTypesCache || DEFAULT_BILL_TYPES);
  const [loading, setLoading] = useState(!_billTypesCache);

  useEffect(() => {
    if (_billTypesCache) return;
    billTypeAPI.list()
      .then(r => {
        const types = (r.data?.bill_types || []).map(bt => ({
          code: bt.code, label: bt.label || bt.name || bt.code,
          party_type: bt.party_type, is_active: bt.is_active !== false, ...bt
        }));
        if (types.length > 0) {
          _billTypesCache = types;
          setBillTypes(types);
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const getLabel = useCallback((code) => {
    const found = billTypes.find(bt => bt.code === code);
    return found?.label || code?.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase()) || '';
  }, [billTypes]);

  const getStyle = useCallback((code) => {
    const styles = {
      supplier_bill: 'bg-sky-100 text-sky-700', subcontractor_bill: 'bg-pink-100 text-pink-700',
      labour_bill: 'bg-emerald-100 text-emerald-700', staff_claim: 'bg-yellow-100 text-yellow-700',
      office_expense: 'bg-slate-100 text-slate-700', site_transfer_bill: 'bg-orange-100 text-orange-700',
    };
    return styles[code] || 'bg-gray-100 text-gray-700';
  }, []);

  return { billTypes, loading, getLabel, getStyle };
}

export function usePaymentTypes() {
  const [paymentTypes, setPaymentTypes] = useState(_paymentTypesCache || DEFAULT_PAYMENT_TYPES);
  const [loading, setLoading] = useState(!_paymentTypesCache);

  useEffect(() => {
    if (_paymentTypesCache) return;
    api.get(`${BACKEND_URL}/api/payment-types`)
      .then(r => {
        const types = (r.data?.payment_types || []).map(pt => ({
          code: pt.code, label: pt.label || pt.name || pt.code,
          party_type: pt.party_type, is_active: pt.is_active !== false, ...pt
        }));
        if (types.length > 0) {
          _paymentTypesCache = types;
          setPaymentTypes(types);
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  const getLabel = useCallback((code) => {
    const found = paymentTypes.find(pt => pt.code === code);
    return found?.label || code?.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase()) || '';
  }, [paymentTypes]);

  const getPartyType = useCallback((code) => {
    const found = paymentTypes.find(pt => pt.code === code);
    return found?.party_type || null;
  }, [paymentTypes]);

  return { paymentTypes, loading, getLabel, getPartyType };
}
