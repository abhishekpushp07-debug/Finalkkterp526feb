// A saved master (unit, item category, item, party) tells every open screen to re-read its lists: one global list, fresh everywhere.
const MASTER_PATH = /^\/api\/(masters\/(units|item-categories)|items|parties)(\/|$)/;

export const signalMasterSaved = (response) => {
  const method = (response.config?.method || 'get').toLowerCase();
  const path = (response.config?.url || '').replace(/^https?:\/\/[^/]+/, '').split('?')[0];
  if (method !== 'get' && MASTER_PATH.test(path)) window.dispatchEvent(new Event('sitepe:masters-changed'));
  return response;
};
