import { Directory } from "expo-file-system";
import * as Sharing from "expo-sharing";
import { Alert, Platform } from "react-native";

const toast = (m: string) => void import("@/src/ui/Toast").then((t) => t.toast(m)); // lazy: keeps the file helpers free of reanimated (units)

/** Phase 82 REQ-1309: the file's type from its name (the website's name, e.g. "Bills Register.xlsx"). */
const MIME: Record<string, string> = {
  xlsx: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  xls: "application/vnd.ms-excel",
  pdf: "application/pdf",
  csv: "text/csv",
};
export const mimeOf = (name: string) => MIME[name.split(".").pop()?.toLowerCase() ?? ""] ?? "application/octet-stream";

/** Android: "Share karo" (the share sheet) or "Downloads me rakho" (the system folder picker, opened at Download — no storage permission). Elsewhere: the share sheet. */
export async function handOut(uri: string, name: string, bytes: ArrayBuffer): Promise<void> {
  const mimeType = mimeOf(name);
  const share = () => Sharing.shareAsync(uri, { mimeType, dialogTitle: name });
  if (Platform.OS !== "android") return share();
  const pick = await new Promise<"share" | "save" | null>((ok) =>
    Alert.alert(name, "File taiyaar hai", [{ text: "Downloads me rakho", onPress: () => ok("save") }, { text: "Share karo", onPress: () => ok("share") }], { cancelable: true, onDismiss: () => ok(null) }),
  );
  if (pick === "share") return share();
  if (pick === "save") await saveDownload(name, mimeType, bytes);
}

async function saveDownload(name: string, mimeType: string, bytes: ArrayBuffer) {
  try {
    const dir = await Directory.pickDirectoryAsync("content://com.android.externalstorage.documents/tree/primary%3ADownload");
    dir.createFile(name, mimeType).write(new Uint8Array(bytes));
    toast(`${name} Downloads me rakh di`);
  } catch {
    toast("File nahi rakhi gayi");
  }
}
