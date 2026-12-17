import { useRouter } from "expo-router";
import { ChevronRight } from "@/src/icons";
import { useState } from "react";
import { StyleSheet, View } from "react-native";

import { nayeOf } from "@/src/content";
import type { Catalog } from "@/src/pipeline";
import { radius, space, useTheme } from "@/src/theme";
import { IrisRim } from "@/src/ui/flux/Iris";
import { Pane, Track } from "@/src/ui/glass/Material";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/**
 * D-36 Home "Naye reports" (guide 5.2.0 `naye`), after the existing groups: the Important group first as raised glass
 * cards (glass Track + Pane, flux Iris rim), then the other groups as plain lines, all in the website's order. A line
 * opens its report as any report (a `form_of` line is a view shown alone: its own id, D-38). No groups → nothing.
 */
export function Naye({ catalog }: { catalog: Catalog }) {
  const router = useRouter();
  const { colors } = useTheme();
  const naye = nayeOf(catalog);
  if (!naye) return null;
  const open = (id: string) => router.push(`/report/${id}`);
  return (
    <View testID="naye" style={s.gap}>
      <Txt v="title" testID="naye-title">
        {naye.name}
      </Txt>
      {naye.groups.map((g, gi) => (
        <View key={g.key} testID={`naye-group-${g.key}`} style={s.gap}>
          {boxStarts(naye.groups, gi, naye.name) ? (
            <Txt v="title" testID={`naye-box-${g.key}`} style={s.box}>
              {g.box}
            </Txt>
          ) : null}
          <Txt v="micro" muted>
            {g.name}
          </Txt>
          {gi === 0 && g.key === "important" ? (
            <View style={s.cards}>
              {g.lines.map((l) => (
                <Card key={l.report} id={`naye-card-${l.report}`} name={l.name} onPress={() => open(l.report)} />
              ))}
            </View>
          ) : (
            <View style={[s.lines, { borderColor: colors.rim }]}>
              {g.lines.map((l, i) => (
                <Press key={l.report} testID={`naye-line-${l.report}`} label={l.name} onPress={() => open(l.report)} style={[s.line, i > 0 && { borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.divider }]}>
                  <Txt v="card" style={s.grow} lines={2}>
                    {l.name}
                  </Txt>
                  <ChevronRight size={16} color={colors.muted} />
                </Press>
              ))}
            </View>
          )}
        </View>
      ))}
    </View>
  );
}

/** 5.5 §1: a new heading where the website's `box` changes (the first box is the section's own title). */
const boxStarts = (groups: { box: string | null }[], at: number, title: string) => {
  const box = groups[at].box;
  if (!box) return false;
  const before = at === 0 ? title : groups[at - 1].box ?? title;
  return box !== before;
};

/** One raised Important card: thick glass with the iris rim, bigger than a line. */
function Card({ id, name, onPress }: { id: string; name: string; onPress: () => void }) {
  const { colors } = useTheme();
  const [box, setBox] = useState({ w: 0, h: 0 });
  return (
    <Press testID={id} label={name} squish glow={radius.lg} onPress={onPress} style={[s.card, { boxShadow: `0 8px 22px ${colors.bubbleSheenB}` }]}>
      <View style={StyleSheet.absoluteFill} onLayout={(e) => setBox({ w: e.nativeEvent.layout.width, h: e.nativeEvent.layout.height })} pointerEvents="none" />
      <Track radius={radius.lg} />
      <Pane radius={radius.lg} />
      {box.w ? <IrisRim width={box.w} height={box.h} radius={radius.lg} soft /> : null}
      <Txt v="card" lines={3}>
        {name}
      </Txt>
    </Press>
  );
}

const s = StyleSheet.create({
  gap: { gap: space.sm },
  box: { marginTop: space.lg },
  cards: { flexDirection: "row", flexWrap: "wrap", gap: space.sm },
  card: { width: "48%", flexGrow: 1, minHeight: 92, padding: space.lg, borderRadius: radius.lg, justifyContent: "flex-end", overflow: "hidden" },
  lines: { borderRadius: radius.lg, borderWidth: 1, overflow: "hidden" },
  line: { minHeight: 52, paddingHorizontal: space.lg, paddingVertical: space.sm, flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
});
