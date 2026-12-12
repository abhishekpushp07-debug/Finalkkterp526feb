import { Directory, File, Paths } from "expo-file-system";
import * as Sharing from "expo-sharing";

import { call } from "@/src/door";

type Got = { name: string; bytes: ArrayBuffer };

export const fileName = (res: Response) => {
  const head = res.headers.get("Content-Disposition") ?? "";
  return (/filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(head)?.[1] ?? "report").trim();
};

const read = async (res: Response): Promise<Got> => ({ name: decodeURIComponent(fileName(res)), bytes: await res.arrayBuffer() });

const folder = () => new Directory(Paths.cache, "exports");

export function clearExports() {
  const dir = folder();
  if (dir.exists) dir.delete();
}

export async function shareFile(path: string): Promise<string | null> {
  const a = await call<Got>(path, undefined, read);
  if (a.kind !== "ok") return a.kind === "line" ? a.line : null;
  const dir = folder();
  if (!dir.exists) dir.create();
  const file = new File(dir, a.data.name);
  if (file.exists) file.delete();
  file.create();
  file.write(new Uint8Array(a.data.bytes));
  try {
    await Sharing.shareAsync(file.uri);
  } finally {
    if (file.exists) file.delete();
  }
  return null;
}
