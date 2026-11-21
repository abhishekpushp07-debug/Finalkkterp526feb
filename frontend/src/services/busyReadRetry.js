// Reads are safe to repeat. A GET is retried quietly when:
//  - 423: it overlapped someone else's save ("data changed during this read");
//  - 429: the gateway asked us to slow down (many people on one office internet);
//  - 502/503/504 or no answer: the server is restarting or briefly busy.
// Writes are never retried here (keyed writes have their own same-key retry in requestManager).
const DELAYS_MS = { 423: [400, 900], 429: [900, 2200, 4500], busy: [600, 1500, 3500] };

const kind = error => {
  const status = error.response?.status;
  if (status === 423) return 423;
  if (status === 429) return 429;
  if (!error.response || [502, 503, 504].includes(status)) return error.code === 'ERR_CANCELED' ? null : 'busy';
  return null;
};

export const installBusyReadRetry = instance => {
  instance.interceptors.response.use(r => r, async error => {
    const config = error.config;
    const reason = config && kind(error);
    const attempt = config?.__busyReadRetries || 0;
    const delays = reason && DELAYS_MS[reason];
    if (!delays || (config.method || 'get').toLowerCase() !== 'get' || attempt >= delays.length || config.signal?.aborted) {
      return Promise.reject(error);
    }
    config.__busyReadRetries = attempt + 1;
    const asked = Number(error.response?.headers?.['retry-after']) * 1000;
    const wait = Math.min(8000, asked > 0 ? asked : delays[attempt]) + Math.random() * 250;
    await new Promise(resolve => setTimeout(resolve, wait));
    return instance.request(config);
  });
  return instance;
};
