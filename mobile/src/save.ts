import { type Answer, call } from "@/src/door";

export const freshKey = () => `app-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;

const NO_ANSWER_TRIES = 3;
const pause = (ms: number) => new Promise((done) => setTimeout(done, ms));

/**
 * One change (POST / PUT / DELETE) with its Idempotency-Key: when no answer comes back the same body goes again with the same key,
 * so the website saves it once; 423 waits 2 s and tries again (door rule).
 */
export async function sendChange<T>(path: string, body: object | undefined, key: string, method?: "PUT" | "DELETE"): Promise<Answer<T>> {
  let answer: Answer<T> = { kind: "line", line: "Internet nahi hai", again: true, dropped: true };
  for (let n = 0; n < NO_ANSWER_TRIES; n++) {
    if (n > 0) await pause(1500 * n);
    answer = await call<T>(path, body, undefined, 3, { headers: { "Idempotency-Key": key }, timeout: 20_000, method });
    if (!(answer.kind === "line" && answer.dropped)) return answer;
  }
  return answer;
}
