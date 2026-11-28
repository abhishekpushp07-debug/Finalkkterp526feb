// TDS Register: talks to /api/reports/tds-register. Every figure comes from the server; the screen only shows it.
import { saveAs } from 'file-saver';
import api from './managedAxios';

const BASE = '/api/reports/tds-register';

// Indian financial year and quarter of a date (Apr-Jun = Q1 ... Jan-Mar = Q4).
export const fyOf = (iso) => {
  const [y, m] = iso.split('-').map(Number);
  const first = m >= 4 ? y : y - 1;
  return `${first}-${String(first + 1).slice(2)}`;
};
export const quarterOf = (iso) => `Q${[4, 4, 4, 1, 1, 1, 2, 2, 2, 3, 3, 3][Number(iso.split('-')[1]) - 1]}`;
export const fyChoices = (today, back = 5) => {
  const first = Number(fyOf(today).slice(0, 4));
  return Array.from({ length: back + 1 }, (_, i) => `${first - i}-${String(first - i + 1).slice(2)}`);
};
export const QUARTERS = [['Q1', 'Q1 · Apr–Jun'], ['Q2', 'Q2 · Jul–Sep'], ['Q3', 'Q3 · Oct–Dec'], ['Q4', 'Q4 · Jan–Mar'], ['FY', 'Whole year']];

export const registerQuery = filters => ({ fy: filters.fy, quarter: filters.quarter, ...(filters.site_ids.length ? { site_ids: filters.site_ids.join(',') } : {}) });

export const tdsRegisterApi = {
  get: filters => api.get(BASE, { params: registerQuery(filters) }).then(r => r.data),
  // The Excel of the filters on screen: Summary + one sheet per tab.
  excel: async (filters) => {
    const r = await api.get(`${BASE}/excel`, { params: registerQuery(filters), responseType: 'blob' });
    saveAs(r.data, `TDS_Register_FY${filters.fy}_${filters.quarter}.xlsx`);
  },
};
