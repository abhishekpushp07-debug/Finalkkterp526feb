import { useLocalSearchParams } from "expo-router";
import { StyleSheet } from "react-native";

import { EntryBody } from "@/src/checking/EntryBody";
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
      {entry.kind === "ok" ? <EntryBody detail={entry.data} testID="entry" /> : null}
    </Frame>
  );
}

const s = StyleSheet.create({ bone: { height: 220 } });
