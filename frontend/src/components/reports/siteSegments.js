// One rule for every report: an inactive site keeps its full line and its money in every total.
// It is only shown last, under "Inactive sites". Nothing here changes a number.
const SITE_TABLES = new Set(['by_site', 'sites', 'site_table']);
const SITE_NAME_KEYS = ['site', 'site_name'];
const OTHER_IDENTITY = ['item', 'item_id', 'party', 'party_id', 'staff', 'staff_id', 'supplier', 'date', 'month', 'stage', 'txn_no', 'ref', 'bill_no'];
const NOT_ADDED = /pct|percent|margin|rate|days|avg|sl_no|serial|^sn$/;
const EMPTY = { ids: new Set(), names: new Set(), known: new Set() };
let current = EMPTY;

export const directoryOf = sites => {
  const list = sites || [], inactive = list.filter(s => s.status === 'inactive');
  if (!inactive.length) return EMPTY;
  const activeNames = new Set(list.filter(s => s.status !== 'inactive').map(s => s.name));
  return { ids: new Set(inactive.map(s => s.id)), names: new Set(inactive.map(s => s.name).filter(n => !activeNames.has(n))),
    known: new Set(list.flatMap(s => [s.id, s.name])) };
};
// Kept for code that is not a component (exports).
export const rememberSites = sites => { current = directoryOf(sites); };

const nameOf = (row, siteRow) => [...SITE_NAME_KEYS, ...(siteRow ? ['name'] : [])].map(k => row[k]).find(v => v && typeof v === 'string') || null;
const refsOf = (row, siteRow) => (row.site_id ? [row.site_id] : [...(siteRow ? [row.identity, row.source_id] : []), nameOf(row, siteRow)]).filter(Boolean);

// siteRow = the row itself is a site's line (so its own id / name may name the site).
export const isInactiveRow = (row, dir = current, siteRow = false) => Boolean(row) && dir.ids.size > 0
  && refsOf(row, siteRow).some(ref => dir.ids.has(ref) || dir.names.has(ref));

const oneLinePerSite = rows => {
  const refs = rows.map(r => r.site_id || nameOf(r, false));
  return refs.every(Boolean) && new Set(refs).size === refs.length && !rows.some(r => OTHER_IDENTITY.some(k => r[k] != null && r[k] !== ''));
};
const siteWise = (name, rows) => rows.every(r => r && typeof r === 'object' && !Array.isArray(r)) && (SITE_TABLES.has(name) || oneLinePerSite(rows));

// null when the table is not site-wise or holds no inactive site; else the same rows, inactive sites last.
export const segmentRows = (name, rows, dir = current) => {
  if (!dir.ids.size || !Array.isArray(rows) || !rows.length || !siteWise(name, rows)) return null;
  const inactive = rows.filter(r => isInactiveRow(r, dir, true));
  if (!inactive.length) return null;
  const active = rows.filter(r => !isInactiveRow(r, dir, true));
  const allSites = active.every(r => refsOf(r, true).some(ref => dir.known.has(ref)));
  return { rows: [...active, ...inactive], split: active.length, activeLabel: allSites ? 'Active sites' : 'Active sites + company-level rows' };
};

export const siteCellKey = keys => ['site', 'site_name', 'name'].find(k => keys.includes(k)) || keys[0];
// Legacy auto tables: a column is added up only when every row holds a number and it is not a rate / percent / serial.
export const groupSum = (rows, key) => (NOT_ADDED.test(key) || !rows.every(r => typeof r[key] === 'number') ? null
  : rows.reduce((total, r) => total + Math.round(r[key] * 100), 0) / 100);

const withStatus = (row, status) => {
  const at = ['site', 'site_name', 'name'].find(k => typeof row[k] === 'string');
  if (!at) return { ...row, site_status: status };
  return Object.fromEntries(Object.entries(row).flatMap(([k, v]) => (k === 'site_status' ? [] : k === at ? [[k, v], ['site_status', status]] : [[k, v]])));
};
const marked = (name, rows, dir) => {
  const seg = segmentRows(name, rows, dir);
  return seg ? seg.rows.map((r, i) => withStatus(r, i >= seg.split ? 'inactive' : refsOf(r, true).some(ref => dir.known.has(ref)) ? 'active' : '')) : rows;
};
const markAll = (obj, dir) => Object.fromEntries(Object.entries(obj).map(([k, v]) => [k, Array.isArray(v) ? marked(k, v, dir) : v]));

// Export payload: site-wise tables go out in the same order as the screen, with a Site Status column.
export const segmentPayload = (data, dir = current) => {
  if (!dir.ids.size || !data || typeof data !== 'object' || Array.isArray(data)) return data;
  const top = markAll(data, dir);
  return data.sections && typeof data.sections === 'object' && !Array.isArray(data.sections) ? { ...top, sections: markAll(data.sections, dir) } : top;
};
