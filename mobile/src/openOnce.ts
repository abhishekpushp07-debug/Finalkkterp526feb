import { type Href, useRouter } from "expo-router";

/**
 * Phase 59 pocket 18 / JRN-592: a quick double tap on a tile, line, ring or book opens one screen, not two (a second
 * push of the same address within 500 ms is dropped; any other address opens as before). Same push; nothing else changes.
 */
let last = 0;
let lastHref = "";

export function useOpenOnce(): (href: Href) => void {
  const router = useRouter();
  return (href) => {
    const now = Date.now();
    const key = JSON.stringify(href);
    if (key === lastHref && now - last < 500) return;
    last = now;
    lastHref = key;
    router.push(href);
  };
}
