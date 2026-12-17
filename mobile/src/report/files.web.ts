import { call } from "@/src/door";

type Got = { name: string; blob: Blob };

const read = async (res: Response): Promise<Got> => {
  const head = res.headers.get("Content-Disposition") ?? "";
  const name = (/filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(head)?.[1] ?? "report").trim();
  return { name: decodeURIComponent(name), blob: await res.blob() };
};

export function clearExports() {}

export type Shared = { line: string; status?: number; dropped?: boolean } | null;

export async function shareFile(path: string): Promise<string | null> {
  return (await fetchShare(path))?.line ?? null;
}

export async function fetchShare(path: string): Promise<Shared> {
  const a = await call<Got>(path, undefined, read);
  if (a.kind !== "ok") return a.kind === "line" ? { line: a.line, status: a.status, dropped: a.dropped } : null;
  const url = URL.createObjectURL(a.data.blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = a.data.name;
  link.click();
  URL.revokeObjectURL(url);
  return null;
}
