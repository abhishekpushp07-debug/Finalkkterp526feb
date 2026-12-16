import { StyleSheet, View } from "react-native";
import Svg, { Circle, G } from "react-native-svg";

import { show } from "@/src/format";
import type { Block, Tone } from "@/src/report/types";
import { space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Txt } from "@/src/ui/Txt";

type Of<T extends Block["type"]> = { block: Extract<Block, { type: T }>; testID: string };
const CYCLE: Tone[] = ["teal", "blue", "purple", "gold", "green", "rose", "navy", "slate"];

function useColour() {
  const { tone } = useTheme();
  return (t: Tone | undefined, i: number) => tone[t ?? CYCLE[i % CYCLE.length]];
}

const top = (values: (number | null)[]) => Math.max(1, ...values.map((v) => Math.abs(v ?? 0)));

export function Bars({ block, testID }: Of<"bars">) {
  const { colors } = useTheme();
  const colour = useColour();
  const max = top(block.rows.map((r) => r.value));
  return (
    <GlassCard testID={testID} style={s.card}>
      {block.title ? <Txt v="label">{block.title}</Txt> : null}
      {block.rows.map((r, i) => (
        <View key={`${r.label}-${i}`} style={s.bar}>
          <View style={s.barHead}>
            <Txt v="small" style={s.grow} lines={1}>
              {r.label}
            </Txt>
            <Txt v="small" muted>
              {show(r.value, block.kind)}
            </Txt>
          </View>
          <View style={[s.track, { backgroundColor: colors.border }]}>
            <View style={[s.fill, { width: `${(Math.abs(r.value ?? 0) / max) * 100}%`, backgroundColor: colour(r.tone, i) }]} />
          </View>
        </View>
      ))}
    </GlassCard>
  );
}

const R = 52;
const C = 2 * Math.PI * R;

export function Donut({ block, testID }: Of<"donut">) {
  const { colors } = useTheme();
  const colour = useColour();
  const whole = block.slices.reduce((sum, x) => sum + Math.abs(x.value ?? 0), 0) || 1;
  const parts = block.slices.map((x) => (Math.abs(x.value ?? 0) / whole) * C);
  const starts = parts.map((_, i) => parts.slice(0, i).reduce((a, b) => a + b, 0));
  return (
    <GlassCard testID={testID} style={s.card}>
      {block.title ? <Txt v="label">{block.title}</Txt> : null}
      <View style={s.donutRow}>
        <Svg width={128} height={128}>
          <G transform="rotate(-90 64 64)">
            <Circle cx={64} cy={64} r={R} stroke={colors.border} strokeWidth={14} fill="none" />
            {block.slices.map((x, i) => (
              <Circle key={`${x.label}-${i}`} cx={64} cy={64} r={R} stroke={colour(x.tone, i)} strokeWidth={14} fill="none" strokeDasharray={`${parts[i]} ${C - parts[i]}`} strokeDashoffset={-starts[i]} />
            ))}
          </G>
        </Svg>
        <View style={s.legend}>
          {block.slices.map((x, i) => (
            <View key={`${x.label}-${i}`} style={s.key}>
              <View style={[s.swatch, { backgroundColor: colour(x.tone, i) }]} />
              <Txt v="caption" style={s.grow} lines={2}>
                {x.label}
              </Txt>
              <Txt v="caption" muted>
                {show(x.value, block.kind)}
              </Txt>
            </View>
          ))}
        </View>
      </View>
    </GlassCard>
  );
}

export function Columns({ block, testID }: Of<"columns">) {
  const { colors } = useTheme();
  const colour = useColour();
  const max = top(block.series.flatMap((x) => x.values));
  return (
    <GlassCard testID={testID} style={s.card}>
      {block.title ? <Txt v="label">{block.title}</Txt> : null}
      <View style={[s.plot, { borderBottomColor: colors.borderStrong }]}>
        {block.categories.map((c, ci) => (
          <View key={`${c}-${ci}`} style={s.group}>
            <View style={s.sticks}>
              {block.series.map((x, si) => (
                <View key={x.name} style={[s.stick, { height: `${(Math.abs(x.values[ci] ?? 0) / max) * 100}%`, backgroundColor: colour(x.tone, si) }]} />
              ))}
            </View>
            <Txt v="micro" muted lines={1}>
              {c}
            </Txt>
          </View>
        ))}
      </View>
      {block.series.map((x, si) => (
        <View key={x.name} style={s.key}>
          <View style={[s.swatch, { backgroundColor: colour(x.tone, si) }]} />
          <Txt v="caption" style={s.grow}>
            {x.name}
          </Txt>
          <Txt v="caption" muted lines={1} style={s.values}>
            {x.values.map((v) => show(v, block.kind)).join(" · ")}
          </Txt>
        </View>
      ))}
    </GlassCard>
  );
}

const s = StyleSheet.create({
  card: { padding: space.lg, gap: space.sm },
  bar: { gap: 4 },
  barHead: { flexDirection: "row", gap: space.sm },
  grow: { flex: 1 },
  track: { height: 8, borderRadius: 4, overflow: "hidden" },
  fill: { height: 8, borderRadius: 4 },
  donutRow: { flexDirection: "row", alignItems: "center", gap: space.lg },
  legend: { flex: 1, gap: 6 },
  key: { flexDirection: "row", alignItems: "center", gap: space.sm },
  swatch: { width: 10, height: 10, borderRadius: 5 },
  plot: { height: 140, flexDirection: "row", alignItems: "flex-end", gap: space.xs, borderBottomWidth: StyleSheet.hairlineWidth, paddingBottom: 2 },
  group: { flex: 1, height: "100%", justifyContent: "flex-end", alignItems: "center", gap: 2 },
  sticks: { flex: 1, width: "100%", flexDirection: "row", alignItems: "flex-end", justifyContent: "center", gap: 2 },
  stick: { flex: 1, maxWidth: 14, borderTopLeftRadius: 4, borderTopRightRadius: 4 },
  values: { flex: 1.4, textAlign: "right" },
});
