import { useLocalSearchParams } from "expo-router";
import { StyleSheet, View } from "react-native";

import { History } from "@/src/icons";
import { useMakeDrill } from "@/src/report/drill";
import type { EntryOpen } from "@/src/report/types";
import { radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

import { EntryBody } from "@/src/checking/EntryBody";
import { originalOf } from "@/src/checking/original";
import type { Detail } from "@/src/checking/types";
import { useLoad } from "@/src/shell";
import { Frame } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { Problem } from "@/src/ui/Problem";

/** A register row's own entry (`_open.path`): read only here, never Check / Flag / Reject (decisions live in the Checking tab). */
export default function EntryRoute() {
  const { path, title } = useLocalSearchParams<{ path: string; title?: string }>();
  const [entry, again] = useLoad<Detail>(path);
  return (
    <Frame testID="entry" title={title || "Entry"} back>
      {entry.kind === "loading" ? <GlassCard style={s.bone} /> : null}
      {entry.kind === "line" ? <Problem testID="entry-error" line={entry.line} onAgain={again} /> : null}
      {entry.kind === "refused" ? <Problem testID="entry-error" line={entry.line} /> : null}
      {entry.kind === "ok" && originalOf(entry.data) ? <Original open={originalOf(entry.data)!} /> : null}
      {entry.kind === "ok" ? <EntryBody detail={entry.data} testID="entry" /> : null}
    </Frame>
  );
}

/**
 * 5.6 §2: a reverse entry's answer names its original (`original`, the same shape as a row's `_open`): one small pill
 * opens it through the same entry-open path, as a new step (Back returns to the reverse entry). No `original` → no pill.
 */
function Original({ open }: { open: EntryOpen }) {
  const { colors } = useTheme();
  const drill = useMakeDrill(0);
  const title = open.title || "Asli entry";
  return (
    <View style={s.row}>
      <Press testID="entry-original" label={title} slop={4} onPress={() => drill(open)} style={[s.pill, { backgroundColor: colors.bubble, borderColor: colors.rim }]}>
        <History size={15} color={colors.onSurface} />
        <Txt v="label">{title}</Txt>
      </Press>
    </View>
  );
}

const s = StyleSheet.create({
  bone: { height: 220 },
  row: { flexDirection: "row" },
  pill: { minHeight: 40, flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1 },
});
