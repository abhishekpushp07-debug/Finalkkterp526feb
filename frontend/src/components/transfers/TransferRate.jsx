// A transfer line's rate: the stock's book rate (source site average cost, fixed at dispatch) and the rate typed on the request.
import React from 'react';
import { formatRate } from '../../services/api';

const noteOf = (book, typed) => {
  if (book == null) return 'Dispatch par stock ka average rate lagega';
  return typed && Math.abs(typed - book) >= 0.005 ? `Aapka rate ${formatRate(typed)} · stock ka average rate laga` : '';
};

export const TransferRate = ({ line, testId }) => {
  const book = line.carrying_rate ?? null;
  const typed = line.final_rate || line.base_rate || line.rate || 0;
  const note = noteOf(book, typed);
  return <span data-testid={testId}>{formatRate(book ?? typed)}{note && <span className="block text-[11px] font-normal text-slate-500">{note}</span>}</span>;
};
