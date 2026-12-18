import { LinearGradient } from "expo-linear-gradient";
import { StyleSheet, View } from "react-native";

import { show } from "@/src/format";
import type { Block } from "@/src/report/types";
import { radius, space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Txt } from "@/src/ui/Txt";

type Of<T extends Block["type"]> = { block: Extract<Block, { type: T }>; testID: string };

export function Heading({ block, testID }: Of<"heading">) {
  return (
    <Txt v="card" testID={testID} style={s.heading}>
      {block.text}
    </Txt>
  );
}

export function Headline({ block, testID }: Of<"headline">) {
  const { colors } = useTheme();
  return (
    <View testID={testID} style={[s.headline, { borderColor: colors.rim, boxShadow: `0 8px 24px ${colors.bubbleGlow}` }]}>
      <LinearGradient colors={[colors.meshTeal, colors.meshSky, colors.surfaceTertiary]} start={{ x: 0, y: 0 }} end={{ x: 1, y: 1 }} style={[StyleSheet.absoluteFill, s.round]} />
      <Txt v="small" muted>
        {block.label}
      </Txt>
      <Txt v="number" testID={`${testID}-value`}>
        {show(block.value, block.kind)}
      </Txt>
      {block.sub ? (
        <Txt v="caption" muted>
          {block.sub}
        </Txt>
      ) : null}
    </View>
  );
}

export function Facts({ block, testID }: Of<"facts">) {
  const { colors } = useTheme();
  return (
    <GlassCard testID={testID} style={s.card}>
      {block.title ? <Txt v="label">{block.title}</Txt> : null}
      {block.items.map(([label, text], i) => (
        <View key={`${label}-${i}`} style={[s.fact, i > 0 && { borderTopColor: colors.divider, borderTopWidth: StyleSheet.hairlineWidth }]}>
          <Txt v="small" muted style={s.factLabel}>
            {label}
          </Txt>
          <Txt v="label" style={s.factText}>
            {text}
          </Txt>
        </View>
      ))}
    </GlassCard>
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

export function Note({ block, testID }: Of<"note">) {
  return (
    <Txt v="small" muted testID={testID} style={s.note}>
      {block.text}
    </Txt>
  );
}

const s = StyleSheet.create({
  heading: { marginTop: space.sm },
  headline: { borderRadius: radius.lg, borderWidth: 1, padding: space.lg, gap: space.xs, overflow: "hidden" },
  round: { borderRadius: radius.lg },
  card: { padding: space.lg, gap: space.xs },
  fact: { flexDirection: "row", gap: space.md, paddingVertical: space.sm },
  factLabel: { flex: 1 },
  factText: { flex: 1.4, textAlign: "right" },
  bullet: { flexDirection: "row", gap: space.sm, alignItems: "flex-start" },
  dot: { width: 6, height: 6, borderRadius: 3, marginTop: 7 },
  grow: { flex: 1 },
  note: { paddingHorizontal: space.xs },
});
