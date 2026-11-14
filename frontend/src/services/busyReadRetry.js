// A read that overlapped someone else's save gets 423 ("data changed during this read").
// Reads are safe to repeat, so retry GETs quietly a couple of times before showing an error.
const DELAYS_MS = [400, 900];

export const installBusyReadRetry = instance => {
  instance.interceptors.response.use(r => r, async error => {
    const config = error.config;
    const attempt = config?.__busyReadRetries || 0;
    if (!config || error.response?.status !== 423 || (config.method || 'get').toLowerCase() !== 'get'
        || attempt >= DELAYS_MS.length || config.signal?.aborted) return Promise.reject(error);
    config.__busyReadRetries = attempt + 1;
    await new Promise(resolve => setTimeout(resolve, DELAYS_MS[attempt]));
    return instance.request(config);
  });
  return instance;
};
