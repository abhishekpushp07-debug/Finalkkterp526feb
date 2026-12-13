import type { Decided, Verdict } from "@/src/checking/types";
import { type Answer, call } from "@/src/door";

export const freshKey = () => `app-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;

const NO_ANSWER_TRIES = 3;
const pause = (ms: number) => new Promise((done) => setTimeout(done, ms));

/** One decision: the same Idempotency-Key on every retry when no answer comes back, so the website saves it once. */
export async function decide(module: string, id: string, verdict: Verdict, reason: string, key: string): Promise<Answer<Decided>> {
  const body = verdict === "checked" ? { status: verdict, confirmed: true } : { status: verdict, reason };
  let answer: Answer<Decided> = { kind: "line", line: "Internet nahi hai", again: true, dropped: true };
  for (let n = 0; n < NO_ANSWER_TRIES; n++) {
    if (n > 0) await pause(1500 * n);
    answer = await call<Decided>(`/checking/${module}/${id}`, body, undefined, 3, { headers: { "Idempotency-Key": key }, timeout: 20_000 });
    if (!(answer.kind === "line" && answer.dropped)) return answer;
  }
  return answer;
}
