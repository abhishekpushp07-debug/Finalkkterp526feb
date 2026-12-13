import type { Decided, Verdict } from "@/src/checking/types";
import type { Answer } from "@/src/door";
import { sendChange } from "@/src/save";

export { freshKey } from "@/src/save";

/** One decision: the same Idempotency-Key on every retry when no answer comes back, so the website saves it once. */
export async function decide(module: string, id: string, verdict: Verdict, reason: string, key: string): Promise<Answer<Decided>> {
  const body = verdict === "checked" ? { status: verdict, confirmed: true } : { status: verdict, reason };
  return sendChange<Decided>(`/checking/${module}/${id}`, body, key);
}
