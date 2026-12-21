import { Directory, File, Paths } from "expo-file-system";

import { handOut } from "@/src/android/fileOut";
import { call } from "@/src/door";

type Got = { name: string; bytes: ArrayBuffer };

export const fileName = (res: Response) => {
  const head = res.headers.get("Content-Disposition") ?? "";
  return (/filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(head)?.[1] ?? "report").trim();
};

/** Phase 34 (F-34-2): the website's file name is only ever a name inside the exports folder, never a path ("../x" → "x"). */
export const safeName = (name: string) => {
  const last = name.split(/[\\/]/).pop() ?? "";
  return last && last !== "." && last !== ".." ? last : "report";
};

const read = async (res: Response): Promise<Got> => ({ name: safeName(decodeURIComponent(fileName(res))), bytes: await res.arrayBuffer() });

const folder = () => new Directory(Paths.cache, "exports");

export function clearExports() {
  const dir = folder();
  if (dir.exists) dir.delete();
}

/** The file's answer: null = shared; else the line, with the HTTP status (409 / 413 → the background route, D-47). */
export type Shared = { line: string; status?: number; dropped?: boolean } | null;

export async function shareFile(path: string): Promise<string | null> {
  return (await fetchShare(path))?.line ?? null;
}

export async function fetchShare(path: string): Promise<Shared> {
  const a = await call<Got>(path, undefined, read);
  if (a.kind !== "ok") return a.kind === "line" ? { line: a.line, status: a.status, dropped: a.dropped } : null;
  const dir = folder();
  if (!dir.exists) dir.create();
  const file = new File(dir, a.data.name);
  if (file.exists) file.delete();
  file.create();
  file.write(new Uint8Array(a.data.bytes));
  try {
    await handOut(file.uri, a.data.name, a.data.bytes); // Phase 82 REQ-1309: share sheet or Downloads (Android), right name + type
  } finally {
    if (file.exists) file.delete();
  }
  return null;
}
