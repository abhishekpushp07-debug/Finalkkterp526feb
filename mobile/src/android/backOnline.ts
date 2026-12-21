import { useEffect, useRef } from "react";

import { useOnline } from "@/src/checking/online";

/** Phase 82 REQ-1303: `fn` runs once each time the phone's network comes back (off → on); never on the first draw. */
export function useBackOnline(fn: () => void) {
  const online = useOnline();
  const was = useRef(online);
  useEffect(() => {
    if (!was.current && online) fn();
    was.current = online;
  }, [online, fn]);
}

/** A read that failed only because the network dropped keeps what was already shown (pure, unit-tested). */
export const keepShown = (dropped: boolean | undefined, hadData: boolean) => !!dropped && hadData;
