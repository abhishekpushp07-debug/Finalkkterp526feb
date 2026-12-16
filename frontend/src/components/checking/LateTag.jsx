// Phase 2 (Owner 2026-12-16): an entry written on a later day than its own day: "2 din baad likhi" and when it was really written.
const writtenAt = at => {
  const d = new Date(at);
  return Number.isNaN(d.getTime()) ? '' : d.toLocaleString('en-IN', { timeZone: 'Asia/Kolkata', day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
};

export function LateTag({ entry, testId }) {
  if (!entry?.late_days) return null;
  const at = writtenAt(entry.written_at);
  return (
    <span data-testid={testId} title={at ? `Likhi gayi: ${at}` : undefined}
      style={{ fontSize: 9, fontWeight: 700, padding: '2px 8px', borderRadius: 20, background: 'rgba(14,116,144,0.1)', color: '#0e7490', whiteSpace: 'nowrap' }}>
      {entry.late_days} din baad likhi{at ? ` · ${at}` : ''}
    </span>);
}
