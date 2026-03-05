/**
 * Runtime config reader — prevents stale build-time URLs after forks.
 *
 * Priority: window.__RUNTIME_CONFIG__ (injected at serve time) > process.env (build time)
 * This ensures even if the build is stale, the correct URL is used.
 */
export function getRuntimeConfig(key) {
  const runtime = window.__RUNTIME_CONFIG__ || {};
  const val = runtime[key];
  // Use runtime value if non-empty, else fall back to build-time
  if (val && val.length > 0) return val;
  return process.env[key] || '';
}

export const BACKEND_URL = getRuntimeConfig('REACT_APP_BACKEND_URL');
