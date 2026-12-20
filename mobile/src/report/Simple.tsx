import { LinearGradient } from "expo-linear-gradient";
import { StyleSheet, View } from "react-native";

import { show } from "@/src/format";
import { PctBar, pctOf } from "@/src/report/Bar";
import { Clamp } from "@/src/report/Clamp";
import type { Block } from "@/src/report/types";
import { font, radius, space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Txt } from "@/src/ui/Txt";

type Of<T extends Block["type"]> = { block: Extract<Block, { type: T }>; testID: string };

export { Facts } from "@/src/report/FactList";

/** Phase 68 REQ-1024: a quiet section title with room above it, so sections read apart. */
export function Heading({ block, testID }: Of<"heading">) {
  const { colors } = useTheme();
  return (
    <Txt v="label" color={colors.onSurfaceSecondary} testID={testID} style={s.heading}>
      {block.text}
    </Txt>
  );
}

/** REQ-1022: one hero figure, its label and the website's sub line; no colour of the app's own. */
export function Headline({ block, testID }: Of<"headline">) {
  const { colors } = useTheme();
  const pct = pctOf(block.kind, block.label, block.value);
  return (
    <View testID={testID} style={[s.headline, { borderColor: colors.rim, boxShadow: `0 8px 24px ${colors.bubbleGlow}` }]}>
      <LinearGradient colors={[colors.meshTeal, colors.meshSky, colors.surfaceTertiary]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={[StyleSheet.absoluteFill, s.round]} />
      <Txt v="small" muted>
        {block.label}
      </Txt>
      <Txt v="number" testID={`${testID}-value`}>
        {show(block.value, block.kind)}
      </Txt>
      {pct !== null ? <PctBar value={pct} testID={`${testID}-bar`} /> : null}
      {block.sub ? (
        <Txt v="caption" muted>
          {block.sub}
        </Txt>
      ) : null}
    </View>
  );
}

export function Bullets({ block, testID }: Of<"bullets">) {
  const { colors } = useTheme();
  return (
    <GlassCard testID={testID} style={s.card}>
      {block.items.map((item, i) => (
        <View key={`${i}-${item}`} style={s.bullet}>
          <View style={[s.dot, { backgroundColor: colors.teal }]} />
          <Txt v="body" style={s.grow}>
            {item}
          </Txt>
        </View>
      ))}
    </GlassCard>
  );
}

/** REQ-1020: a long note is 2 lines + "aur padho". */
export const Note = ({ block, testID }: Of<"note">) => <Clamp text={block.text} testID={testID} style={s.note} />;

const s = StyleSheet.create({
  heading: { marginTop: space.xl, marginBottom: space.xs, fontFamily: font("SemiBold") },
  headline: { borderRadius: radius.lg, borderWidth: 1, padding: space.lg, gap: space.xs, overflow: "hidden" },
  round: { borderRadius: radius.lg },
  card: { padding: space.lg, gap: space.xs },
  bullet: { flexDirection: "row", gap: space.sm, alignItems: "flex-start" },
  dot: { width: 6, height: 6, borderRadius: 3, marginTop: 7 },
  grow: { flex: 1 },
  note: { paddingHorizontal: space.xs },
});
