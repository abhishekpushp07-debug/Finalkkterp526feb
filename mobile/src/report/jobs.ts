import { useEffect, useState } from "react";
import { AppState } from "react-native";

import { type Answer, call } from "@/src/door";

/** 5.4 §1 background jobs: `POST /jobs/check`, `POST /jobs/files/{report}/{fmt}`, `GET /jobs/{id}`, `GET /jobs/{id}/file`. */
export type Job<R = unknown> = {
  id: string;
  kind: string;
  status: "queued" | "running" | "done" | "failed";
  done: number;
  total: number;
  result: R | null;
  file: unknown;
  error: string | null;
};

export type JobLook<R = unknown> =
  | { kind: "starting" }
  | { kind: "waiting"; done: number; total: number; status: string }
  | { kind: "done"; job: Job<R> }
  | { kind: "failed"; line: string }
  /** 404: the job is gone (replaced by a newer start, or not this person's) → "Dobara shuru karo". */
  | { kind: "gone" }
  | { kind: "line"; line: string };

export const EVERY_MS = 3000;
const POLL_MS = 10_000;
const FAILED = "Server beech me ruk gaya";

/** What one `GET /jobs/{id}` (or the start answer) means for the screen. `null` = keep waiting (a dropped poll asks again). */
export function lookOf<R>(a: Answer<{ job: Job<R> } | Job<R>>): JobLook<R> | null {
  if (a.kind === "ok") {
    const job = ("job" in (a.data as object) ? (a.data as { job: Job<R> }).job : a.data) as Job<R>;
    if (!job || typeof job !== "object") return { kind: "line", line: "This report could not be read" };
    if (job.status === "done") return { kind: "done", job };
    // a failed job carries the website's own line (423 another job on the company, 3 minutes without news …)
    if (job.status === "failed") return { kind: "failed", line: job.error || FAILED };
    return { kind: "waiting", done: Number(job.done) || 0, total: Number(job.total) || 0, status: job.status };
  }
  if (a.kind === "line") {
    if (a.status === 404) return { kind: "gone" };
    // another job runs on the company: a failed job with the website's own line
    if (a.status === 423) return { kind: "failed", line: a.detail || a.line };
    return a.dropped ? null : { kind: "line", line: a.line };
  }
  return null;
}

export const jobIdOf = (a: Answer<{ job: Job } | Job>): string | null => {
  if (a.kind !== "ok") return null;
  const job = "job" in (a.data as object) ? (a.data as { job: Job }).job : (a.data as Job);
  return job && typeof job.id === "string" ? job.id : null;
};

/**
 * Asks `GET /jobs/{id}` every 3 s, one request at a time; pauses while the app is in the background and asks at once
 * on return. Stops on done / failed / gone / a refusal. Framework-free so the unit tests drive it with fake timers.
 */
export class Poller<R = unknown> {
  private timer: ReturnType<typeof setTimeout> | null = null;
  private asking = false;
  private paused = false;
  private over = false;

  constructor(
    private id: string,
    private onLook: (look: JobLook<R>) => void,
    private ask: (path: string) => Promise<Answer<{ job: Job<R> } | Job<R>>> = (path) => call(path, undefined, undefined, 0, { timeout: POLL_MS }),
    private every = EVERY_MS,
  ) {}

  start() {
    this.next(0);
  }

  pause() {
    this.paused = true;
    if (this.timer) clearTimeout(this.timer);
    this.timer = null;
  }

  resume() {
    if (!this.paused || this.over) return;
    this.paused = false;
    this.next(0);
  }

  stop() {
    this.over = true;
    this.pause();
  }

  private next(ms: number) {
    if (this.over || this.paused || this.asking) return;
    if (this.timer) clearTimeout(this.timer);
    this.timer = setTimeout(() => void this.once(), ms);
  }

  private async once() {
    this.timer = null;
    if (this.over || this.paused) return;
    this.asking = true;
    const a = await this.ask(`/jobs/${this.id}`);
    this.asking = false;
    if (this.over || a.kind === "gone") return;
    const look = lookOf<R>(a);
    if (look) this.onLook(look);
    if (look && look.kind !== "waiting") return void (this.over = true);
    this.next(this.every);
  }
}

/** A job for one screen / sheet (`begin` must be a stable function, e.g. `startCheck`): it asks the website to begin (a new start replaces the old one of that kind). */
export function useJob<R>(begin: () => Promise<Answer<{ job: Job<R> } | Job<R>>>) {
  const [look, setLook] = useState<JobLook<R>>({ kind: "starting" });
  const [round, setRound] = useState(0);
  useEffect(() => {
    let live = true;
    let poller: Poller<R> | null = null;
    const watch = AppState.addEventListener("change", (state) => (state === "active" ? poller?.resume() : poller?.pause()));
    void begin().then((a) => {
      if (!live || a.kind === "gone") return;
      const id = jobIdOf(a as Answer<{ job: Job } | Job>);
      const first = lookOf<R>(a);
      // no job to watch: the start's own answer (423 → failed with the website line, 404 → start again, any other line)
      if (!id) return setLook(first && first.kind !== "waiting" ? first : { kind: "line", line: a.kind === "line" ? a.line : "Thodi der me dobara" });
      if (first) setLook(first);
      if (first && first.kind !== "waiting") return;
      poller = new Poller<R>(id, (l) => live && setLook(l));
      poller.start();
      if (AppState.currentState === "background") poller.pause();
    });
    return () => {
      live = false;
      poller?.stop();
      watch.remove();
    };
  }, [round, begin]);
  const again = () => {
    setLook({ kind: "starting" });
    setRound((n) => n + 1);
  };
  return [look, again] as const;
}

/** Start Check everything in the background (5.4 §1). */
export const startCheck = <R>() => call<{ job: Job<R> }>("/jobs/check", {}, undefined, 0);

/** Start an Excel / PDF in the background with the screen's filters (5.4 §1). */
export const startFile = (report: string, fmt: string, tail: string) => call<{ job: Job }>(`/jobs/files/${report}/${fmt}${tail}`, {}, undefined, 0);
