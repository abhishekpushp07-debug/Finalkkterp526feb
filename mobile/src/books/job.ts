import { useEffect, useState } from "react";

import { call } from "@/src/door";
import type { BookState } from "@/src/pipeline";

export type OutlinePage = { title: string; subtitle: string; tag: string };
export type OutlineChapter = { key: string; title: string; tagline: string; used: string; error: string | null; pages: OutlinePage[] };
export type JobMeta = { title: string; company: string; scope: string; period: { text: string }; generated_at: string };
export type BookJob = {
  id: string;
  status: "queued" | "running" | "done" | "failed";
  step: string;
  error: string;
  state: BookState;
  meta: JobMeta | null;
  sections: { key: string; title: string; pages: number }[];
  month: string | null;
};

export type JobLook = { kind: "waiting"; step: string } | { kind: "done"; job: BookJob } | { kind: "failed"; error: string } | { kind: "line"; line: string };

const EVERY = 1500;

/** GET /universal/books/{id} every 1.5 s while queued / running (one request at a time, REQ-163, Q-26). */
export function useJob(id: string) {
  const [look, setLook] = useState<JobLook>({ kind: "waiting", step: "" });
  useEffect(() => {
    let live = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    const ask = async () => {
      const a = await call<BookJob>(`/universal/books/${id}`, undefined, undefined, undefined, { timeout: 10_000 });
      if (!live) return;
      if (a.kind === "ok") {
        const job = a.data;
        if (job.status === "done") return setLook({ kind: "done", job });
        if (job.status === "failed") return setLook({ kind: "failed", error: job.error });
        setLook({ kind: "waiting", step: job.step });
      } else if (a.kind === "gone") return;
      // A refusal (e.g. 404 "This book is no longer kept…") ends the wait; only a dropped connection keeps asking.
      else if (a.kind === "line" && !a.dropped) return setLook({ kind: "line", line: a.line });
      timer = setTimeout(() => void ask(), EVERY);
    };
    void ask();
    return () => {
      live = false;
      clearTimeout(timer);
    };
  }, [id]);
  return look;
}

// Outlines read in this session, so a chapter screen knows its pages without asking again.
const outlines = new Map<string, OutlineChapter[]>();

export function useOutline(id: string, ready: boolean) {
  const [got, setGot] = useState<{ chapters: OutlineChapter[] } | { line: string } | null>(() => (outlines.has(id) ? { chapters: outlines.get(id) ?? [] } : null));
  useEffect(() => {
    if (!ready || outlines.has(id)) return;
    let live = true;
    void call<{ chapters: OutlineChapter[] }>(`/universal/books/${id}/outline`).then((a) => {
      if (!live) return;
      if (a.kind === "ok") outlines.set(id, a.data.chapters);
      setGot(a.kind === "ok" ? { chapters: a.data.chapters } : { line: a.kind === "line" ? a.line : "" });
    });
    return () => {
      live = false;
    };
  }, [id, ready]);
  return got;
}

export const forgetOutlines = () => outlines.clear();
