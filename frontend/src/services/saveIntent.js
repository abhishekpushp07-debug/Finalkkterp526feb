// Every save carries a key so a double click or a network retry never makes a second entry.
const unkeyedPath = /^\/api\/(auth|client-errors|business-commands)(\/|$)/;

export async function prepareSaveIntent(config) {
  const method = (config.method || 'get').toLowerCase();
  const path = (config.url || '').replace(/^https?:\/\/[^/]+/, '').split('?')[0];
  if (!['post', 'put', 'patch', 'delete'].includes(method) || !path.startsWith('/api/') || unkeyedPath.test(path)
      || config.data instanceof FormData || config.headers?.['Idempotency-Key']) return null;
  // Per-tab storage distinguishes separately opened entry forms. Store only a
  // fingerprint + random key, never tokens, amounts, documents or bank details.
  const material = `${sessionStorage.getItem('sitepe-tab-id') || ''}:${localStorage.getItem('token')}:${method}:${path}:${JSON.stringify(config.data ?? null)}`;
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(material));
  const fingerprint = [...new Uint8Array(digest)].map(b => b.toString(16).padStart(2, '0')).join('');
  const storageKey = `sitepe-save-${fingerprint}`;
  let key = sessionStorage.getItem(storageKey);
  if (!key) { key = crypto.randomUUID(); sessionStorage.setItem(storageKey, key); }
  config.headers = { ...config.headers, 'Idempotency-Key': key };
  return () => sessionStorage.removeItem(storageKey);
}

export function signalSaveStatus(state, message = '') {
  window.dispatchEvent(new CustomEvent('sitepe-save-status', { detail: { state, message } }));
}