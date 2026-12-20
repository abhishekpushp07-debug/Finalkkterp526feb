import { type ComponentRef, useRef } from "react";
import { useOpenOnce } from "@/src/openOnce";
import { ChevronRight, LayoutList } from "@/src/icons";
import { StyleSheet, View } from "react-native";

import { GRID, reportIndex } from "@/src/content";
import { Stagger, useFirstPaint } from "@/src/motion";
import type { Catalog } from "@/src/pipeline";
import { radius, space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { LiquidOrb } from "@/src/ui/LiquidOrb";
import { morphFrom, tapped } from "@/src/ui/Morph";
import { Txt } from "@/src/ui/Txt";

export function Grid({ catalog }: { catalog: Catalog }) {
  const push = useOpenOnce();
  const { colors, tone, scheme } = useTheme();
  const index = reportIndex(catalog);
  const tiles = GRID.filter((t) => index.has(t.id));
  const first = useFirstPaint();
  return (
    <View style={s.wrap}>
      <View style={s.grid}>
        {tiles.map((t, i) => (
          <Stagger key={t.id} i={i} on={first} style={tiles.length % 2 === 1 && i === tiles.length - 1 ? s.full : s.cell}>
            <Tile t={t} onOpen={() => push(`/report/${t.id}`)} tint={`${tone[t.tone]}${scheme === "light" ? "0D" : "14"}`} />
          </Stagger>
        ))}
      </View>
      <Press testID="grid-all-reports" glow={radius.md} onPress={() => push("/all-reports")}>
        <GlassCard style={s.all}>
          <LiquidOrb icon={LayoutList} tone="teal" level={0.68} size={44} />
          <Txt v="card" style={s.grow}>
            All reports
          </Txt>
          <ChevronRight size={20} color={colors.muted} />
        </GlassCard>
      </Press>
    </View>
  );
}

/** One Home tile; its name flies into the report's title bar (D-65). */
function Tile({ t, onOpen, tint }: { t: (typeof GRID)[number]; onOpen: () => void; tint: string }) {
  const box = useRef<ComponentRef<typeof View>>(null);
  const mark = () => morphFrom(box, t.name, 16);
  return (
    <Press
      testID={`grid-${t.id}`}
      glow={radius.md}
      onPressIn={mark}
      onPress={() => {
        tapped();
        onOpen();
      }}
    >
      <GlassCard style={[s.tile, { backgroundColor: tint }]}>
        <LiquidOrb icon={t.icon} tone={t.tone} level={0.68} size={46} testID={`orb-grid-${t.id}`} />
        <View ref={box} collapsable={false}>
          <Txt v="card" lines={2}>
            {t.name}
          </Txt>
        </View>
      </GlassCard>
    </Press>
  );
}

const s = StyleSheet.create({
  wrap: { gap: space.md },
  grid: { flexDirection: "row", flexWrap: "wrap", justifyContent: "space-between", rowGap: space.md },
  cell: { width: "48.2%" },
  full: { width: "100%" },
  tile: { padding: space.md + 2, gap: space.sm, height: 100, justifyContent: "space-between" },
  all: { padding: space.lg, flexDirection: "row", alignItems: "center", gap: space.md },
  grow: { flex: 1 },
});
