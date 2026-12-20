// Home period chips. The chosen chip is remembered on this device only (not saved with company data).
// "All" = the last 10 years: owner decision 2026-12-20.
import { daysAgoIST } from '../../utils/istDate';

const KEY = 'sp-home-range';
export const RANGES = [['1M', 30], ['3M', 90], ['6M', 180], ['1Y', 365], ['2Y', 730], ['All', 3650]];
export const rangeFrom = daysAgoIST;

export const savedRange = () => {
  try {
    const days = Number(localStorage.getItem(KEY));
    return RANGES.some(([, d]) => d === days) ? days : 365;
  } catch {
    return 365;
  }
};

export const keepRange = (days) => {
  try { localStorage.setItem(KEY, String(days)); } catch { /* private mode: kept for this visit only */ }
};
