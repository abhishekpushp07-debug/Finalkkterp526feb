import React, { useState } from 'react';
import { ArrowLeft, ArrowRight, KeyRound, Loader2 } from 'lucide-react';
import { AuthError } from '../AuthError';
import { PinField } from './PinField';

// Shown instead of the dashboard when the person has no sign-in PIN yet (old account, or the PIN was reset).
export const CreatePinScreen = ({ name, owner, busy, error, onSubmit, onBack }) => {
  const [pin, setPin] = useState('');
  const [confirm, setConfirm] = useState('');
  const [problem, setProblem] = useState('');

  const submit = e => {
    e.preventDefault();
    if (busy) return;
    if (pin.length !== 4) { setProblem('PIN must be exactly 4 digits'); return; }
    if (pin !== confirm) { setProblem('The two PINs do not match. Enter them again.'); setConfirm(''); return; }
    setProblem('');
    onSubmit(pin, confirm);
  };

  return (
    <div data-testid="create-pin-page" className="app-shell" style={{
      minHeight: '100dvh', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', padding: '24px 20px',
      fontFamily: "'Manrope', 'Inter', sans-serif", overflowY: 'auto',
      background: 'linear-gradient(165deg, #f0fdfa 0%, #ecfdf5 30%, #f0fdf4 60%, #faf5ff 100%)',
    }}>
      <form onSubmit={submit} data-testid="create-pin-form" style={{
        width: '100%', maxWidth: 360, background: 'rgba(255,255,255,0.96)', borderRadius: 24, padding: '28px 24px',
        border: '1px solid rgba(13,148,136,0.15)', boxShadow: '0 8px 32px rgba(13,148,136,0.12), 0 2px 8px rgba(0,0,0,0.04)',
      }}>
        <div style={{ width: 52, height: 52, borderRadius: 16, marginBottom: 16, display: 'flex', alignItems: 'center', justifyContent: 'center',
          background: 'linear-gradient(135deg, #0d9488, #7c3aed)', boxShadow: '0 8px 24px rgba(13,148,136,0.3)' }}>
          <KeyRound style={{ width: 24, height: 24, color: '#fff' }} />
        </div>
        <h1 style={{ fontSize: 22, fontWeight: 900, color: '#0f172a', margin: '0 0 6px', letterSpacing: '-0.02em' }}>Create your PIN</h1>
        <p style={{ fontSize: 12.5, color: '#64748b', margin: '0 0 22px', lineHeight: 1.6 }} data-testid="create-pin-intro">
          {name ? `${name}, from` : 'From'} now on you sign in with company code, phone number and this 4-digit PIN.
        </p>
        <PinField label="New PIN" value={pin} onChange={setPin} testId="create-pin-new" autoFocus size={52} />
        <PinField label="Enter the PIN again" value={confirm} onChange={setConfirm} testId="create-pin-confirm" accent="#7c3aed" size={52} />
        <p style={{ fontSize: 11, color: '#92400e', background: '#fffbeb', border: '1px solid #fde68a', borderRadius: 10, padding: '8px 10px',
          margin: '0 0 16px', lineHeight: 1.5 }} data-testid="create-pin-note">
          Remember this PIN and do not share it. You cannot change it yourself: if you forget it, only {owner ? 'SitePe support' : 'your company Owner'} can reset it.
        </p>
        <AuthError message={problem || error} testId="create-pin-error" />
        <button type="submit" disabled={busy} data-testid="create-pin-submit" style={{
          width: '100%', height: 52, borderRadius: 14, border: 'none', color: '#fff', fontSize: 15, fontWeight: 800,
          background: busy ? 'rgba(13,148,136,0.5)' : 'linear-gradient(135deg, #0d9488 0%, #0891b2 100%)', cursor: busy ? 'wait' : 'pointer',
          display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 8, boxShadow: busy ? 'none' : '0 8px 24px rgba(13,148,136,0.35)',
        }}>
          {busy ? <Loader2 style={{ width: 20, height: 20, animation: 'spin 1s linear infinite' }} /> : <>Save PIN and continue <ArrowRight style={{ width: 18, height: 18 }} /></>}
        </button>
        <button type="button" onClick={onBack} disabled={busy} data-testid="create-pin-back" style={{
          width: '100%', height: 40, marginTop: 8, borderRadius: 12, border: 'none', background: 'transparent', color: '#64748b', fontSize: 12.5,
          fontWeight: 700, cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 6,
        }}>
          <ArrowLeft style={{ width: 14, height: 14 }} />Back to sign in
        </button>
      </form>
      <style>{`@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }`}</style>
    </div>
  );
};
