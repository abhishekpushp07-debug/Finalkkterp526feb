import { FileDown, FileText } from "@/src/icons";
import { useEffect, useRef, useState } from "react";
import { ActivityIndicator, StyleSheet, View } from "react-native";

import { call } from "@/src/door";
import { shareFile } from "@/src/report/files";
import { radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

type Made = { status: "running" | "done" | "failed"; error?: string };
const EVERY = 2000;

/** Book PDF / Excel: POST the file job, POST again every 2 s while running, then fetch → share box → delete (REQ-169, REQ-174). */
export function BookFile({ id, fmt, title }: { id: string; fmt: "pdf" | "xlsx"; title: string }) {
  const { colors } = useTheme();
  const [busy, setBusy] = useState(false);
  const [line, setLine] = useState<string | null>(null);
  const live = useRef(true);
  useEffect(
    () => () => {
      live.current = false;
    },
    [],
  );
  const path = `/universal/books/${id}/files/${fmt}`;
  const make = async (): Promise<string | null> => {
    for (;;) {
      const a = await call<Made>(path, {}, undefined, 0);
      if (!live.current) return null;
      if (a.kind !== "ok") return a.kind === "line" ? a.line : null;
      if (a.data.status === "done") return shareFile(path);
      // F-36-2: the website's error, or the app's line when it sent none (was "": nothing shown at all)
      if (a.data.status === "failed") return a.data.error || "This file could not be made";
      await new Promise((done) => setTimeout(done, EVERY));
    }
  };
  const go = () => {
    setBusy(true);
    setLine(null);
    void make().then((l) => {
      if (!live.current) return;
      setBusy(false);
      setLine(l);
    });
  };
  const Icon = fmt === "pdf" ? FileText : FileDown;
  return (
    <View style={s.wrap}>
      <Press testID={`book-file-${fmt}`} onPress={busy ? undefined : go} style={[s.pill, { backgroundColor: colors.surfaceTertiary, borderColor: colors.borderStrong }]}>
        {busy ? <ActivityIndicator size="small" color={colors.teal} /> : <Icon size={16} color={colors.onSurface} />}
        <Txt v="label">{busy ? "Ban raha hai..." : title}</Txt>
      </Press>
      {line ? (
        <Txt v="caption" color={colors.roseInk} testID={`book-file-${fmt}-error`}>
          {line}
        </Txt>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { flex: 1, gap: 4 },
  pill: { height: 46, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.sm },
});
