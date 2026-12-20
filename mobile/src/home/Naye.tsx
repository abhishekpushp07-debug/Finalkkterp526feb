import { useOpenOnce } from "@/src/openOnce";
import { ChevronRight, Star } from "@/src/icons";
import { useState, type ComponentRef, useRef } from "react";
import { StyleSheet, type StyleProp, View, type ViewStyle } from "react-native";

import { nayeOf } from "@/src/content"; import { groupLook } from "@/src/home/groupLook";
import type { Catalog } from "@/src/pipeline";
import { radius, space, useTheme } from "@/src/theme";
import { IrisRim } from "@/src/ui/flux/Iris";
import { Pane, Track } from "@/src/ui/glass/Material";
import { Press } from "@/src/ui/Press"; import { GlossPill } from "@/src/ui/GlossPill"; import { LiquidOrb } from "@/src/ui/LiquidOrb";
import { SectionLabel } from "@/src/ui/SectionLabel";
import { morphFrom, tapped } from "@/src/ui/Morph";
import { Txt } from "@/src/ui/Txt";

/**
 * D-36 Home "Naye reports" (guide 5.2.0 `naye`), after the existing groups: the Important group first as raised glass
 * cards (glass Track + Pane, flux Iris rim), then the other groups as plain lines, all in the website's order. A line
 * opens its report as any report (a `form_of` line is a view shown alone: its own id, D-38). No groups → nothing.
 */
export function Naye({ catalog }: { catalog: Catalog }) {
  const push = useOpenOnce();
  const { colors } = useTheme();
  const naye = nayeOf(catalog);
  if (!naye) return null;
  const open = (id: string) => push(`/report/${id}`);
  return (
    <View testID="naye" style={s.section}>
      <Txt v="title" testID="naye-title">
        {naye.name}
      </Txt>
      {naye.groups.map((g, gi) => (
        <View key={g.key} testID={`naye-group-${g.key}`} style={s.gap}>
          {boxStarts(naye.groups, gi, naye.name) ? (
            <Txt v="card" testID={`naye-box-${g.key}`} style={s.box}>
              {g.box}
            </Txt>
          ) : null}
          {g.key === "important" ? <GlossPill text={g.name} tone="rose" Icon={Star} testID="naye-important-pill" /> : <SectionLabel text={g.name} />}
          {gi === 0 && g.key === "important" ? (
            <View style={s.cards}>
              {g.lines.map((l, i) => (
                <Card key={l.report} id={`naye-card-${l.report}`} name={l.name} look={groupLook(l.report, i, [l.report])} onPress={() => open(l.report)} />
              ))}
            </View>
          ) : (
            <View style={[s.lines, { borderColor: colors.rim }]}>
              {g.lines.map((l, i) => (
                <Line key={l.report} id={l.report} name={l.name} onPress={() => open(l.report)} style={[s.line, i > 0 && { borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: colors.divider }]} />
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

/** One Naye line; its name flies into the report's title bar (D-65). */
function Line({ id, name, onPress, style }: { id: string; name: string; onPress: () => void; style: StyleProp<ViewStyle> }) {
  const { colors } = useTheme();
  const box = useRef<ComponentRef<typeof View>>(null);
  return (
    <Press
      testID={`naye-line-${id}`}
      label={name}
      sheen={0}
      onPressIn={() => morphFrom(box, name, 16)}
      onPress={() => {
        tapped();
        onPress();
      }}
      style={style}
    >
      <View ref={box} collapsable={false} style={s.grow}>
        <Txt v="card" lines={2}>
          {name}
        </Txt>
      </View>
      <ChevronRight size={16} color={colors.muted} />
    </Press>
  );
}

/** One raised Important card: thick glass with the iris rim, bigger than a line. */
function Card({ id, name, look, onPress }: { id: string; name: string; look: ReturnType<typeof groupLook>; onPress: () => void }) {
  const { colors } = useTheme();
  const [box, setBox] = useState({ w: 0, h: 0 });
  const titleBox = useRef<ComponentRef<typeof View>>(null);
  return (
    <Press
      testID={id}
      label={name}
      squish
      glow={radius.lg}
      onPressIn={() => morphFrom(titleBox, name, 16)}
      onPress={() => {
        tapped();
        onPress();
      }}
      style={[s.card, { boxShadow: `0 8px 22px ${colors.bubbleSheenB}` }]}
    >
      <View style={StyleSheet.absoluteFill} onLayout={(e) => setBox({ w: e.nativeEvent.layout.width, h: e.nativeEvent.layout.height })} pointerEvents="none" />
      <Track radius={radius.lg} />
      <Pane radius={radius.lg} />
      {box.w ? <IrisRim width={box.w} height={box.h} radius={radius.lg} soft /> : null}
      <LiquidOrb tone={look.tone} icon={look.icon} level={0.68} size={52} testID={`orb-${id}`} />
      <View ref={titleBox} collapsable={false}>
        <Txt v="card" lines={3}>
          {name}
        </Txt>
      </View>
    </Press>
  );
}

const s = StyleSheet.create({
  section: { gap: space.lg },
  gap: { gap: space.sm },
  box: { marginTop: space.sm },
  cards: { flexDirection: "row", flexWrap: "wrap", gap: space.sm },
  card: { width: "48%", flexGrow: 1, minHeight: 96, padding: space.lg, gap: space.sm, borderRadius: radius.lg, justifyContent: "flex-end", overflow: "hidden" },
  lines: { borderRadius: radius.lg, borderWidth: 1, overflow: "hidden" },
  line: { minHeight: 52, paddingHorizontal: space.lg, paddingVertical: space.sm, flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
});
