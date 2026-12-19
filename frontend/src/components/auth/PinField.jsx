import React, { useContext } from 'react';
import { OTPInput, OTPInputContext, REGEXP_ONLY_DIGITS } from 'input-otp';

const Box = ({ index, accent, size }) => {
  const { char, isActive, hasFakeCaret } = useContext(OTPInputContext).slots[index];
  return (
    <div aria-hidden="true" style={{
      width: size, height: size, borderRadius: 12, display: 'flex', alignItems: 'center', justifyContent: 'center',
      background: 'var(--pin-bg, #fff)', border: `2px solid ${isActive ? accent : char ? `${accent}80` : 'var(--pin-line, #e2e8f0)'}`,
      boxShadow: isActive ? `0 0 0 3px ${accent}1f` : 'none', transition: 'border-color .15s, box-shadow .15s',
    }}>
      {char ? <span style={{ width: 10, height: 10, borderRadius: '50%', background: 'var(--pin-ink, #0f172a)' }} />
        : hasFakeCaret && <span style={{ width: 2, height: size * 0.4, background: accent, animation: 'pinCaret 1.1s steps(1) infinite' }} />}
    </div>
  );
};

// Four boxes for the 4-digit sign-in PIN; the digits are never shown.
// `maxLength` above 4 (sign-in screen only) lets the same box take a longer code; the extra digits show nothing.
export const PinField = ({ label, value, onChange, testId, hint, accent = '#0d9488', size = 46, autoFocus = false, style, labelStyle, maxLength = 4 }) => (
  <div style={{ marginBottom: 16, ...style }}>
    <label style={{ fontSize: 11, fontWeight: 700, color: '#64748b', display: 'block', marginBottom: 6, ...labelStyle }}>{label}</label>
    <OTPInput maxLength={maxLength} value={value} onChange={onChange} pattern={REGEXP_ONLY_DIGITS} inputMode="numeric" autoComplete="off"
      autoFocus={autoFocus} aria-label={label} data-testid={testId} containerClassName="flex items-center gap-2.5">
      {[0, 1, 2, 3].map(i => <Box key={i} index={i} accent={accent} size={size} />)}
    </OTPInput>
    <style>{'@keyframes pinCaret { 0%, 100% { opacity: 1; } 50% { opacity: 0; } }'}</style>
    {hint && <p style={{ fontSize: 10.5, color: '#94a3b8', margin: '6px 0 0', lineHeight: 1.45 }} data-testid={`${testId}-hint`}>{hint}</p>}
  </div>
);
