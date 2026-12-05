// Dates as the company sees them: India time, whatever zone the device clock is set to.
// (toISOString() is UTC: between 00:00 and 05:30 IST it gives yesterday.)
const FMT = new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit' });

export const istDate = (when = new Date()) => {
  const p = Object.fromEntries(FMT.formatToParts(when).map(x => [x.type, x.value]));
  return `${p.year}-${p.month}-${p.day}`;
};

export const todayIST = () => istDate();

export const fyStartIST = () => { const [y, m] = todayIST().split('-').map(Number); return `${m >= 4 ? y : y - 1}-04-01`; };

export const daysAgoIST = days => istDate(new Date(Date.now() - days * 86400000));
