const roots = { bills: 'finance.bill', payments: 'finance.payment', expenses: 'finance.expense', receipts: 'finance.receipt', loans: 'finance.loan', advances: 'finance.advance', salary: 'finance.salary', 'salary-module': 'finance.salary', checking: 'workflow.checking', challans: 'operations.challan', inventory: 'operations.inventory', 'site-transfers': 'operations.site_transfer', roznamcha: 'finance.roznamcha', p2: 'finance.p2', 'fd-bg': 'finance.fd_bg', dashboard: 'reports.dashboard' };
const masters = { projects: 'project', sites: 'site', parties: 'party', items: 'item', banks: 'bank', designations: 'designation' };
export const resourceForPage = path => {
  const p = path.split('/').filter(Boolean);
  if (p[0] === 'admin') return p[1] === 'access-control' ? 'admin.access_control' : 'admin.audit';
  if (p[0] === 'settings') return masters[p[1]] ? `masters.${masters[p[1]]}` : p[1] === 'users' ? 'admin.user' : p[1] === 'masters' || p[1] === 'mappings' ? 'masters' : `operations.${(p[1] || '').replaceAll('-', '_')}`;
  if (p[0] === 'reports') return 'reports';
  return roots[p[0]] || `operations.${(p[0] || '').replaceAll('-', '_')}`;
};
export const canPageAction = (user, path, action, resource) => {
  if (!user) return false;
  if (user.is_super_admin || user.is_owner || user.legacy_access) return true;
  const base = resource || resourceForPage(path);
  return (user.permission_keys || []).some(key => (key.startsWith(`${base}.`)) && (key.endsWith(`.${action}`) || (action === 'write' && /\.(create|edit)$/.test(key))));
};
export const inferControlAction = (text, type, path) => {
  const s = String(text || '').toLowerCase();
  if (/logout|cancel|back|previous|next|close.navigation|clear.filter|refresh|history|search/.test(s)) return null;
  if (/export|download|csv|xlsx|print.pdf/.test(s)) return 'export';
  if (/remove.line|remove.item|remove.row/.test(s) && /new|edit/.test(path)) return 'write';
  if (/delete|remove|trash/.test(s)) return 'delete';
  if (/approve|verify|reject/.test(s)) return 'approve';
  if (/\bedit\b|\bupdate\b|reverse|reversal|toggle.status/.test(s)) return 'edit';
  if (/\badd\b|\bnew\b|\bcreate\b/.test(s)) return 'create';
  if (type === 'submit' || /\bsave\b/.test(s)) return /\/new\b/.test(path) ? 'create' : /\/edit\b/.test(path) ? 'edit' : 'write';
  return null;
};
export const recordForPage = path => {
  const p = path.split('/').filter(Boolean);
  const aliases = { receipts:'govt_receipts', loans:'loans_v2', advances:'staff_advances', 'site-transfers':'site_transfers_v2', banks:'bank_accounts', 'access-control':'users' };
  let collection = p[0] === 'settings' || p[0] === 'admin' ? p[1] : p[0];
  collection = aliases[collection] || collection?.replaceAll('-', '_');
  if (collection === 'inventory' && p.includes('consumptions')) collection = 'stock_transactions';
  const recordId = p.find(value => /^[a-f\d]{8}-[a-f\d-]{27}$/i.test(value));
  return { module: collection, recordId };
};