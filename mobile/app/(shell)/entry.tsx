import { useLocalSearchParams } from "expo-router";
import { StyleSheet, View } from "react-native";

import { show } from "@/src/format";
import { Facts } from "@/src/report/Simple";
import type { Kind, Value } from "@/src/report/types";
import { useLoad } from "@/src/shell";
import { space } from "@/src/theme";
import { Frame } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { Problem } from "@/src/ui/Problem";
import { Txt } from "@/src/ui/Txt";

type Entry = { date?: string; facts: ({ label: string; value: Value; kind: Kind } | string)[]; lines?: Record<string, Value>[]; status?: string };

export default function EntryRoute() {
  const { path, title } = useLocalSearchParams<{ path: string; title?: string }>();
  const [entry, again] = useLoad<Entry>(path);
  return (
    <Frame testID="entry" title={title || "Entry"} back>
      {entry.kind === "loading" ? <GlassCard style={s.bone} /> : null}
      {entry.kind === "line" ? <Problem testID="entry-error" line={entry.line} onAgain={again} /> : null}
      {entry.kind === "refused" ? <Problem testID="entry-error" line={entry.line} /> : null}
      {entry.kind === "ok" ? (
        <>
          <Facts
            testID="entry-facts"
            block={{
              type: "facts",
              items: entry.data.facts.flatMap((f): [string, string][] => (typeof f === "string" ? [] : [[f.label, show(f.value, f.kind)]])),
            }}
          />
          {(entry.data.lines ?? []).map((line, i) => (
            <GlassCard key={i} testID={`entry-line-${i}`} style={s.line}>
              {Object.entries(line).map(([k, v]) => (
                <View key={k} style={s.pair}>
                  <Txt v="caption" muted style={s.grow}>
                    {k}
                  </Txt>
                  <Txt v="label">{show(v, "text")}</Txt>
                </View>
              ))}
            </GlassCard>
          ))}
        </>
      ) : null}
    </Frame>
  );
}

const s = StyleSheet.create({
  bone: { height: 220 },
  line: { padding: space.lg, gap: 4 },
  pair: { flexDirection: "row", gap: space.md },
  grow: { flex: 1 },
});
