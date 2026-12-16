// Owner 2026-12-16: a wallet line shows whom the cash went to (bold) above its narration (small, light). Only one saved: that one; the same text: once.
export const payeeParts = (payee, narration) => {
  const top = (payee || '').trim(), low = (narration || '').trim();
  return top && low && top.toLowerCase() !== low.toLowerCase() ? [top, low] : [top || low, ''];
};

export function PayeeNarration({ payee, narration, onOpen, openTestId, testId, children }) {
  const [top, low] = payeeParts(payee, narration);
  const name = <span className={`font-semibold ${onOpen ? '' : 'text-slate-800'}`} data-testid={`${testId}-name`}>{top || '—'}</span>;
  return (
    <span className="flex flex-col min-w-0" data-testid={testId}>
      <span className="truncate">
        {onOpen ? <button type="button" onClick={onOpen} className="text-teal-700 underline hover:text-teal-900" data-testid={openTestId}>{name}</button> : name}
        {children}
      </span>
      {low && <span className="text-xs text-slate-500 truncate" title={low} data-testid={`${testId}-narration`}>{low}</span>}
    </span>);
}
