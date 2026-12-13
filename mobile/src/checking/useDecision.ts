import { useRef, useState } from "react";

import { decide, freshKey } from "@/src/checking/decide";
import type { Verdict } from "@/src/checking/types";

type Pending = { verdict: Verdict; reason: string; key: string };

/** Sends one decision at a time; keeps the same key for a decision that got no answer ("Dobara bhejo"). */
export function useDecision(module: string, id: string, onDone: (message: string) => void, onWait: (seconds: number | undefined) => void) {
  const [sending, setSending] = useState(false);
  const [errors, setErrors] = useState<string[]>([]);
  const [pending, setPending] = useState<Pending | null>(null);
  const busy = useRef(false);

  const run = async (next: Pending) => {
    if (busy.current) return;
    busy.current = true;
    setSending(true);
    setErrors([]);
    const a = await decide(module, id, next.verdict, next.reason, next.key);
    busy.current = false;
    setSending(false);
    if (a.kind === "gone") return;
    if (a.kind === "quiet") return setErrors(["Thodi der me dobara"]);
    if (a.kind === "line") {
      setPending(a.dropped ? next : null);
      return setErrors([a.line]);
    }
    setPending(null);
    if (a.data.ok) return onDone(a.data.message);
    // An answer without its errors list never breaks the sheet (REQ-216, pocket 11).
    setErrors(a.data.errors ?? []);
    if (a.data.wait) onWait(a.data.remaining_seconds);
  };

  const send = (verdict: Verdict, reason = "") => void run({ verdict, reason, key: freshKey() });
  const retry = () => pending && void run(pending);

  return { send, retry, sending, errors, pending: pending !== null };
}
