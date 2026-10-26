import { pagePolicy, canPermission } from './pagePolicies';
export const resourceForPage = path => pagePolicy(path)?.resources[0] || 'unassigned';
export const canPageAction = (user, path, action, resource) => {
  if (!user) return false;
  const resources = resource ? [resource] : pagePolicy(path)?.resources || [];
  return resources.some(base => (action === 'write' ? ['create', 'edit'] : [action]).some(a => canPermission(user, `${base}.${a}`)));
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