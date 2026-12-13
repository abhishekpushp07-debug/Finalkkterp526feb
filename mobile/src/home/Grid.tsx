import { useRouter } from "expo-router";
import { ChevronRight, LayoutList } from "lucide-react-native";
import { StyleSheet, View } from "react-native";

import { GRID, reportIndex } from "@/src/content";
import type { Catalog } from "@/src/pipeline";
import { radius, space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { ToneBubble } from "@/src/ui/ToneBubble";
import { Txt } from "@/src/ui/Txt";

export function Grid({ catalog }: { catalog: Catalog }) {
  const router = useRouter();
  const { colors, tone, scheme } = useTheme();
  const index = reportIndex(catalog);
  const tiles = GRID.filter((t) => index.has(t.id));
  return (
    <View style={s.wrap}>
      <View style={s.grid}>
        {tiles.map((t, i) => (
          <Press key={t.id} testID={`grid-${t.id}`} glow={radius.md} onPress={() => router.push(`/report/${t.id}`)} style={tiles.length % 2 === 1 && i === tiles.length - 1 ? s.full : s.cell}>
            <GlassCard style={[s.tile, { backgroundColor: `${tone[t.tone]}${scheme === "light" ? "0D" : "14"}` }]}>
              <ToneBubble icon={t.icon} tone={t.tone} />
              <Txt v="card" lines={2}>
                {t.name}
              </Txt>
            </GlassCard>
          </Press>
        ))}
      </View>
      <Press testID="grid-all-reports" glow={radius.md} onPress={() => router.push("/all-reports")}>
        <GlassCard style={s.all}>
          <ToneBubble icon={LayoutList} tone="teal" />
          <Txt v="card" style={s.grow}>
            All reports
          </Txt>
          <ChevronRight size={20} color={colors.muted} />
        </GlassCard>
      </Press>
    </View>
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
