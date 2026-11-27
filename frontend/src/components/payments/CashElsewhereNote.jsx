import React from 'react';
import { useNavigate } from 'react-router-dom';
import { Wallet, Receipt } from 'lucide-react';
import { Button } from '../ui/button';

// Owner rule 2026-11-27: the Payment page pays only from a bank; cash goes out through a wallet or Daily Kharch.
export const CashElsewhereNote = () => {
  const navigate = useNavigate();
  return (
    <div className="p-4 rounded-xl mb-4 border border-amber-200 bg-amber-50 text-amber-900" data-testid="payment-cash-elsewhere">
      <p className="font-semibold text-sm">Cash payment yahan se nahi hota</p>
      <p className="text-xs mt-1 text-amber-800">
        Cash dena ho to Wallet se dijiye (Kharch ka type: Individual, party ke ledger me judta hai) ya Daily Kharch se. Yahan sirf bank se payment hota hai.
      </p>
      <div className="flex flex-wrap gap-2 mt-3">
        <Button type="button" size="sm" variant="outline" className="bg-white" onClick={() => navigate('/roznamcha/wallets')} data-testid="payment-cash-go-wallet">
          <Wallet className="w-4 h-4 mr-1.5" />Wallet se dijiye
        </Button>
        <Button type="button" size="sm" variant="outline" className="bg-white" onClick={() => navigate('/expenses/new')} data-testid="payment-cash-go-kharch">
          <Receipt className="w-4 h-4 mr-1.5" />Daily Kharch
        </Button>
      </div>
    </div>
  );
};
