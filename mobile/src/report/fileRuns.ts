import { useSyncExternalStore } from "react";
import { AppState } from "react-native";

import { fetchShare, type Shared } from "@/src/report/files";
import { jobIdOf, type JobLook, Poller, startFile } from "@/src/report/jobs";

/**
 * F-25-2: an Excel / PDF being made lives here, not in its button. A long report keeps paging while the owner waits, and
 * the list can drop and redraw its footer; the redrawn button shows the same run and the file is still shared.
 */
export type Run = { busy: boolean; behind: boolean; count: { done: number; total: number } | null; line: string | null };
export type FileJob = { report: string; fmt: string; tail: string };

const IDLE: Run = { busy: false, behind: false, count: null, line: null };
const runs = new Map<string, Run>();
const subs = new Set<() => void>();

const put = (key: string, patch: Partial<Run>) => {
  runs.set(key, { ...(runs.get(key) ?? IDLE), ...patch });
  subs.forEach((f) => f());
};
const subscribe = (f: () => void) => {
  subs.add(f);
  return () => void subs.delete(f);
};

export const useRun = (key: string) => useSyncExternalStore(subscribe, () => runs.get(key) ?? IDLE);

/**
 * D-47: a direct file that answers 413 / 504 or runs past the read time goes the background route instead.
 * 5.5 §3 (D-57): a direct `409` is "Is export me 10,000 se zyada entries hain. Tareekh ya site chhoti karke dobara…":
 * the app shows that line as it is (the background job would only fail with the same line).
 */
const BIG = new Set([413, 504]);
const tooBig = (r: Shared) => !!r && (r.dropped || (r.status !== undefined && BIG.has(r.status)));

/** POST /jobs/files/… → poll every 3 s (paused in the background) → GET /jobs/{id}/file → share. */
async function viaJob(key: string, job: FileJob): Promise<string | null> {
  const a = await startFile(job.report, job.fmt, job.tail);
  const id = jobIdOf(a);
  if (!id) return a.kind === "line" ? a.line : a.kind === "quiet" ? "Thodi der me dobara" : null;
  let poller: Poller | null = null;
  const watch = AppState.addEventListener("change", (st) => (st === "active" ? poller?.resume() : poller?.pause()));
  const end = await new Promise<JobLook>((done) => {
    poller = new Poller(id, (look) => (look.kind === "waiting" ? put(key, { count: { done: look.done, total: look.total } }) : done(look)));
    poller.start();
    if (AppState.currentState === "background") poller.pause();
  });
  watch.remove();
  put(key, { count: null });
  if (end.kind === "done") return (await fetchShare(`/jobs/${id}/file`))?.line ?? null;
  if (end.kind === "gone") return "Dobara shuru karo";
  return end.kind === "failed" || end.kind === "line" ? end.line : null;
}

/** One run per file address at a time; a tap while it runs does nothing. */
export async function runFile(path: string, job?: FileJob) {
  if (runs.get(path)?.busy) return;
  put(path, { busy: true, line: null });
  let line: string | null;
  const direct = await fetchShare(path);
  if (job && tooBig(direct)) {
    put(path, { behind: true });
    line = await viaJob(path, job);
  } else line = direct?.line ?? null;
  put(path, { busy: false, behind: false, line });
}
