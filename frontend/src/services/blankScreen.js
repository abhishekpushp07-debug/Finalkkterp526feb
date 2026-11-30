// Emergency Lock: a closed company answers every call with 451 and no words. Any such answer turns the whole screen white.
// One watcher for every way this app talks to the server (all axios instances use XMLHttpRequest; a few places use fetch).
export const BLANK_EVENT = 'company-blank';
const BLANK_STATUS = 451;
const ours = url => String(url || '').includes('/api/');
const signal = () => window.dispatchEvent(new Event(BLANK_EVENT));

if (typeof window !== 'undefined' && !window.__blankWatch) {
  window.__blankWatch = true;
  const open = XMLHttpRequest.prototype.open;
  XMLHttpRequest.prototype.open = function watchedOpen(method, url, ...rest) {
    if (ours(url)) this.addEventListener('loadend', () => { if (this.status === BLANK_STATUS) signal(); });
    return open.call(this, method, url, ...rest);
  };
  const nativeFetch = window.fetch;
  window.fetch = function watchedFetch(input, init) {
    const asked = nativeFetch.call(window, input, init);
    if (ours(typeof input === 'string' ? input : input?.url)) asked.then(res => { if (res.status === BLANK_STATUS) signal(); }).catch(() => {});
    return asked;
  };
}
