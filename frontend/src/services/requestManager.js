/**
 * RequestManager — Concurrency limiter + abort + dedupe for API calls.
 * 
 * TASK A: Max 4 concurrent in-flight. FIFO queue. Writes get priority.
 * TASK B: AbortController — cancel groups on route/filter change.
 * TASK C: Dedupe identical in-flight GETs (same URL+params → reuse promise).
 */

const MAX_CONCURRENT = 4;
let inflight = 0;
const queue = [];               // { run, priority, resolve, reject }
const inflightGets = new Map(); // dedupeKey → Promise
const cancelGroups = new Map(); // groupId → Set<AbortController>

// ── Queue drain ─────────────────────────────────────────────────────────
function drain() {
  if (inflight >= MAX_CONCURRENT || queue.length === 0) return;
  // Priority sort: writes (1) before reads (0)
  queue.sort((a, b) => b.priority - a.priority);
  const item = queue.shift();
  inflight++;
  item.run()
    .then(item.resolve)
    .catch(item.reject)
    .finally(() => { inflight--; drain(); });
}

// ── Dedupe key ──────────────────────────────────────────────────────────
function dedupeKey(method, url, params) {
  if (method !== 'get') return null;
  const p = params ? JSON.stringify(params, Object.keys(params).sort()) : '';
  return `GET:${url}|${p}`;
}

// ── Cancel groups ───────────────────────────────────────────────────────
export function createCancelGroup(groupId) {
  cancelGroup(groupId);
  cancelGroups.set(groupId, new Set());
  return groupId;
}

export function cancelGroup(groupId) {
  const ctrls = cancelGroups.get(groupId);
  if (ctrls) {
    ctrls.forEach(c => { try { c.abort(); } catch {} });
    cancelGroups.delete(groupId);
  }
}

// ── Managed request ─────────────────────────────────────────────────────
export function managedRequest(axiosInstance, config) {
  const method = (config.method || 'get').toLowerCase();
  const isWrite = ['post', 'put', 'delete', 'patch'].includes(method);
  const dk = dedupeKey(method, config.url, config.params);

  // TASK C: Dedupe — reuse in-flight GET
  if (dk && inflightGets.has(dk)) {
    return inflightGets.get(dk);
  }

  // TASK B: AbortController
  const controller = new AbortController();
  if (!config.signal) config.signal = controller.signal;
  if (config._cancelGroup) {
    const group = cancelGroups.get(config._cancelGroup);
    if (group) group.add(controller);
  }

  const run = () => axiosInstance.request(config);

  let promise;
  if (inflight < MAX_CONCURRENT) {
    // Execute immediately
    inflight++;
    promise = run().finally(() => { inflight--; if (dk) inflightGets.delete(dk); drain(); });
  } else {
    // Enqueue
    promise = new Promise((resolve, reject) => {
      queue.push({ run, priority: isWrite ? 1 : 0, resolve, reject });
    }).finally(() => { if (dk) inflightGets.delete(dk); });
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
      fn().then(resolve).catch(reject);
    }, ms));
  });
}

// ── Stats ───────────────────────────────────────────────────────────────
export function getQueueStats() {
  return { inflight, queued: queue.length, deduped: inflightGets.size, groups: cancelGroups.size };
}
