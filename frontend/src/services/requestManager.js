/**
 * RequestManager — Concurrency limiter + abort + dedupe for API calls.
 *
 * TASK A: Max 4 concurrent in-flight. FIFO queue. Writes get priority.
 * TASK B: AbortController — cancel groups on route/filter change.
 * TASK C: Dedupe identical in-flight GETs (same URL+params → reuse promise).
 */

import { prepareSaveIntent, signalSaveStatus } from './saveIntent';
import { toast } from 'sonner';

// Step 18 audit: a list or report that could not load must never look like "no data".
// Pages may still handle the error themselves; this is one short, de-duplicated notice.
let lastLoadNoticeAt = 0;
function noticeFailedLoad(error, isWrite) {
  const status = error?.response?.status;
  if (isWrite || error?.code === 'ERR_CANCELED' || error?.name === 'CanceledError') return;
  if (status && status < 500 && status !== 423) return;
  if (Date.now() - lastLoadNoticeAt < 8000) return;
  lastLoadNoticeAt = Date.now();
  toast.error(status === 423
    ? 'Figure update ho rahe hain (koi save chal raha hai). Thodi der me page dobara kholiye.'
    : 'Some data could not be loaded. Check the connection and open the page again.');
}

// Browsers multiplex over HTTP/2; 4 forced most pages into 2-3 serial waves on mobile networks.
const MAX_CONCURRENT = 8;
let inflight = 0;
const queue = [];               // { run, priority, resolve, reject, label }
const inflightGets = new Map(); // dedupeKey → Promise
const cancelGroups = new Map(); // groupId → Set<AbortController>

// ── Telemetry log ring (last 200 events) ────────────────────────────────
const _log = [];
const LOG_CAP = 200;
let _seqId = 0;
function _emit(type, detail) {
  const entry = { seq: ++_seqId, ts: Date.now(), type, inflight, queued: queue.length, deduped: inflightGets.size, ...detail };
  _log.push(entry);
  if (_log.length > LOG_CAP) _log.shift();
  if (typeof window !== 'undefined' && window.__WEB6P_VERBOSE) {
    console.log(`[RM] ${type}`, entry);
  }
}

// ── Short-lived master-data cache ───────────────────────────────────────
// Only slow-changing master lists (never money, reports or ledgers). Any successful
// write, permission change or new token clears it, so the user's own edits show at once.
// Short copy only to absorb a page's burst of identical list requests; any save by anyone
// (seen as a new X-Company-Revision on any reply) drops it at once.
const MASTER_TTL_MS = 5000;
let lastRevision = null;
function noteRevision(response) {
  const rev = response?.headers?.['x-company-revision'];
  if (!rev) return;
  if (lastRevision !== null && rev !== lastRevision) masterCache.clear();
  lastRevision = rev;
}
const MASTER_PATH = /^\/api\/(sites|projects|party-types|payment-types|bill-types|bank-accounts|saved-filters|user\/widget-settings|masters\/(units|smart\/parties))\/?$/;
const masterCache = new Map(); // key → { at, response }
export function clearMasterCache() { masterCache.clear(); }
if (typeof window !== 'undefined') window.addEventListener('access-permissions-changed', clearMasterCache);
function masterKey(config) {
  const path = String(config.url || '').replace(/^https?:\/\/[^/]+/, '').split('?')[0];
  if ((config.method || 'get').toLowerCase() !== 'get' || config.noCache || !MASTER_PATH.test(path)) return null;
  return `${localStorage.getItem('token') || ''}|${config.url}|${config.params ? JSON.stringify(config.params, Object.keys(config.params).sort()) : ''}`;
}
const copyResponse = r => ({ ...r, data: typeof structuredClone === 'function' ? structuredClone(r.data) : JSON.parse(JSON.stringify(r.data)) });

// ── Queue drain ─────────────────────────────────────────────────────────
function drain() {
  if (inflight >= MAX_CONCURRENT || queue.length === 0) return;
  // Priority sort: writes (1) before reads (0)
  queue.sort((a, b) => b.priority - a.priority);
  const item = queue.shift();
  inflight++;
  _emit('DEQUEUE', { label: item.label });
  item.run()
    .then(item.resolve)
    .catch(item.reject)
    .finally(() => { inflight--; _emit('COMPLETE', { label: item.label }); drain(); });
}

// ── Dedupe key ──────────────────────────────────────────────────────────
function dedupeKey(method, url, params) {
  if (method !== 'get') return null;
  const p = params ? JSON.stringify(params, Object.keys(params).sort()) : '';
  return `GET:${url}|${p}`;
}

// ── Cancel groups ───────────────────────────────────────────────────────
export function createCancelGroup(groupId) {
  cancelGroup(groupId);           // abort any lingering controllers
  cancelGroups.set(groupId, new Set());
  _emit('GROUP_CREATE', { groupId });
  return groupId;
}

export function cancelGroup(groupId) {
  const ctrls = cancelGroups.get(groupId);
  if (ctrls && ctrls.size > 0) {
    const count = ctrls.size;
    ctrls.forEach(c => { try { c.abort(); } catch {} });
    cancelGroups.delete(groupId);
    _emit('GROUP_CANCEL', { groupId, aborted: count });
  } else {
    cancelGroups.delete(groupId);
  }
}

// ── Managed request ─────────────────────────────────────────────────────
// A keyed save that meets another user's save (423) is resent with the SAME key: the server
// either saves it once or replays the first answer, so a busy company never makes the user click again.
const BUSY_WRITE_DELAYS_MS = [300, 600, 900, 1200, 1500, 2000];
// Plan 10 Dec: a screen read that meets a save still being written (423) is asked again; meanwhile "update ho rahe hain", never old figures.
const BUSY_READ_DELAYS_MS = [700, 1500];

async function sendWithBusyRetry(axiosInstance, config, isWrite) {
  for (let attempt = 0; ; attempt++) {
    try {
      return await axiosInstance.request(config);
    } catch (error) {
      const keyed = isWrite && config.headers?.['Idempotency-Key'];
      const recovery = error.response?.headers?.['x-business-command-state'] === 'recovery_required';
      const delays = isWrite ? BUSY_WRITE_DELAYS_MS : BUSY_READ_DELAYS_MS;
      if ((isWrite && (!keyed || recovery)) || error.response?.status !== 423 || attempt >= delays.length
          || config.signal?.aborted) throw error;
      if (!isWrite) { config._busyRetried = true; signalSaveStatus('pending', 'Figure update ho rahe hain…'); }
      await new Promise(resolve => setTimeout(resolve, delays[attempt]));
    }
  }
}

export function managedRequest(axiosInstance, config) {
  const method = (config.method || 'get').toLowerCase();
  const isWrite = ['post', 'put', 'delete', 'patch'].includes(method);
  const dk = dedupeKey(method, config.url, config.params);
  const label = `${method.toUpperCase()} ${(config.url || '').replace(/^https?:\/\/[^/]+/, '')}`;

  // R-BUG-270: a `fresh` read (asked because a newer save was seen) never reuses a cached or in-flight answer from before that save
  const mk = config.fresh ? null : masterKey(config);
  const hit = mk && masterCache.get(mk);
  if (hit && Date.now() - hit.at < MASTER_TTL_MS) {
    _emit('CACHE_HIT', { label });
    return Promise.resolve(copyResponse(hit.response));
  }

  // TASK C: Dedupe — reuse in-flight GET
  if (dk && !config.fresh && inflightGets.has(dk)) {
    _emit('DEDUPE_HIT', { label });
    return inflightGets.get(dk);
  }

  // TASK B: AbortController
  const controller = new AbortController();
  if (!config.signal) config.signal = controller.signal;
  if (config._cancelGroup) {
    const group = cancelGroups.get(config._cancelGroup);
    if (group) group.add(controller);
  }

  const run = async () => {
    const clearIntent = await prepareSaveIntent(config);
    try {
      const response = await sendWithBusyRetry(axiosInstance, config, isWrite);
      noteRevision(response);
      if (response.status >= 200 && response.status < 300) {
        clearIntent?.();
        if (isWrite) clearMasterCache();
        else if (mk) masterCache.set(mk, { at: Date.now(), response: copyResponse(response) });
      }
      // R-BUG-176: only the save itself, or the read that waited for it, clears "update ho rahe hain" (an unrelated quick read never does)
      if ((isWrite || config._busyRetried) && !String(config.url).includes('/auth/') && !String(config.url).includes('/business-commands')) {
        signalSaveStatus('ready');
      }
      return response;
    } catch (error) {
      if (isWrite) clearMasterCache();
      noticeFailedLoad(error, isWrite);
      const status = error.response?.status;
      // Preserve identity on uncertain outcomes and busy saves. A conclusive
      // validation/permission rejection can safely begin a corrected attempt.
      if ([400, 401, 403, 404, 422].includes(status)
          || error.response?.headers?.['x-business-command-state'] === 'rolled_back') clearIntent?.();
      if (status === 423) {
        const detail = error.response?.data?.detail;
        signalSaveStatus('pending', !isWrite ? 'Figure update ho rahe hain…' : typeof detail === 'string' ? detail : 'A save is pending. Do not create a duplicate entry.');
      }
      throw error;
    }
  };

  let promise;
  const forget = () => { if (dk && inflightGets.get(dk) === promise) inflightGets.delete(dk); };   // only its own entry (a newer fresh read may own the key)
  if (inflight < MAX_CONCURRENT) {
    // Execute immediately
    inflight++;
    _emit('FIRE', { label });
    promise = run().finally(() => { inflight--; forget(); _emit('COMPLETE', { label }); drain(); });
  } else {
    // Enqueue
    _emit('ENQUEUE', { label, queueLen: queue.length + 1 });
    promise = new Promise((resolve, reject) => {
      queue.push({ run, priority: isWrite ? 1 : 0, resolve, reject, label });
    }).finally(forget);
  }

  if (dk) inflightGets.set(dk, promise);
  return promise;
}

// ── Debounce ────────────────────────────────────────────────────────────
const timers = new Map();
export function debounce(key, fn, ms = 300) {
  if (timers.has(key)) clearTimeout(timers.get(key));
  return new Promise((resolve, reject) => {
    timers.set(key, setTimeout(() => {
      timers.delete(key);
      _emit('DEBOUNCE_FIRE', { key, delayMs: ms });
      fn().then(resolve).catch(reject);
    }, ms));
  });
}

// ── Stats + log export ──────────────────────────────────────────────────
export function getQueueStats() {
  return { inflight, queued: queue.length, deduped: inflightGets.size, groups: cancelGroups.size };
}
export function getLogRing() {
  return _log.slice();
}
export function resetLogRing() {
  _log.length = 0;
  _seqId = 0;
}
