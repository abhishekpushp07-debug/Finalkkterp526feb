/**
 * RequestManager — Global concurrency limiter + abort + dedupe for API calls.
 * 
 * TASK A: Max 4 concurrent in-flight requests. FIFO queue. Writes (POST/PUT/DELETE) get priority.
 * TASK B: AbortController cancellation — cancel groups on route/filter change.
 * TASK C: Dedupe identical GET requests in-flight (same URL+params → reuse promise).
 */

const MAX_CONCURRENT = 4;

// ── State ───────────────────────────────────────────────────────────────
let inflight = 0;
const queue = [];             // { execute, priority }
const inflightGets = new Map(); // dedupe key → { promise, controller }
const cancelGroups = new Map(); // groupId → Set<AbortController>

// ── Queue processing ────────────────────────────────────────────────────
function drain() {
  while (inflight < MAX_CONCURRENT && queue.length > 0) {
    // Priority sort: writes first (priority=1), reads second (priority=0)
    queue.sort((a, b) => b.priority - a.priority);
    const next = queue.shift();
    inflight++;
    next.execute().finally(() => { inflight--; drain(); });
  }
}

// ── Dedupe key for GET requests ─────────────────────────────────────────
function dedupeKey(config) {
  if (config.method?.toUpperCase() !== 'GET') return null;
  const params = config.params ? JSON.stringify(config.params, Object.keys(config.params || {}).sort()) : '';
  return `${config.url}|${params}`;
}

// ── Cancel group management ─────────────────────────────────────────────
export function createCancelGroup(groupId) {
  // Cancel any existing group with same ID
  cancelGroup(groupId);
  cancelGroups.set(groupId, new Set());
  return groupId;
}

export function cancelGroup(groupId) {
  const controllers = cancelGroups.get(groupId);
  if (controllers) {
    controllers.forEach(c => { try { c.abort(); } catch {} });
    cancelGroups.delete(groupId);
  }
}

export function cancelAllGroups() {
  cancelGroups.forEach((controllers) => {
    controllers.forEach(c => { try { c.abort(); } catch {} });
  });
  cancelGroups.clear();
}

// ── Debounce utility ────────────────────────────────────────────────────
const debounceTimers = new Map();

export function debounce(key, fn, ms = 300) {
  return (...args) => {
    if (debounceTimers.has(key)) clearTimeout(debounceTimers.get(key));
    return new Promise((resolve, reject) => {
      debounceTimers.set(key, setTimeout(() => {
        debounceTimers.delete(key);
        fn(...args).then(resolve).catch(reject);
      }, ms));
    });
  };
}

// ── Install on axios instance ───────────────────────────────────────────
export function installRequestManager(axiosInstance) {
  axiosInstance.interceptors.request.use((config) => {
    // Attach AbortController
    const controller = new AbortController();
    config.signal = config.signal || controller.signal;
    config._controller = controller;

    // Register in cancel group if specified
    if (config._cancelGroup) {
      const group = cancelGroups.get(config._cancelGroup);
      if (group) group.add(controller);
    }

    return config;
  });

  // Wrap adapter to enforce concurrency + dedupe
  const originalAdapter = axiosInstance.defaults.adapter;

  axiosInstance.defaults.adapter = (config) => {
    const isWrite = ['post', 'put', 'delete', 'patch'].includes((config.method || 'get').toLowerCase());
    const priority = isWrite ? 1 : 0;
    const dk = dedupeKey(config);

    // TASK C: Dedupe — reuse in-flight GET promise
    if (dk && inflightGets.has(dk)) {
      return inflightGets.get(dk).promise;
    }

    const execute = () => {
      const adapter = originalAdapter || axiosInstance.defaults.adapter;
      // Use default axios adapter via XMLHttpRequest/fetch
      const p = new Promise((resolve, reject) => {
        // Use the original adapter from axios
        const defaultAdapter = require('axios').defaults.adapter || require('axios/lib/adapters/xhr');
        defaultAdapter(config).then(resolve).catch(reject);
      });

      if (dk) {
        inflightGets.set(dk, { promise: p, controller: config._controller });
        p.finally(() => inflightGets.delete(dk));
      }

      return p;
    };

    // If under limit, execute immediately
    if (inflight < MAX_CONCURRENT) {
      inflight++;
      const p = execute();
      p.finally(() => { inflight--; drain(); });
      return p;
    }

    // Queue it
    return new Promise((resolve, reject) => {
      queue.push({
        priority,
        execute: () => execute().then(resolve).catch(reject),
      });
    });
  };
}

// ── Stats (for debugging/logging) ───────────────────────────────────────
export function getQueueStats() {
  return {
    inflight,
    queued: queue.length,
    deduped: inflightGets.size,
    cancelGroups: cancelGroups.size,
  };
}
