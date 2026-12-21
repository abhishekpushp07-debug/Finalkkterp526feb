import { LinearGradient } from "expo-linear-gradient";
import { useRouter } from "expo-router";
import { ChevronRight } from "@/src/icons";
import { StyleSheet, View } from "react-native";

import { indian } from "@/src/format";
import type { Catalog } from "@/src/pipeline";
import { useShell } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Problem } from "@/src/ui/Problem";
import { Txt } from "@/src/ui/Txt";

const hasChecking = (c: Catalog) => c.groups.some((g) => g.reports.some((r) => r.id === "checking" && r.available !== false));

export function CheckingStrip() {
  const { colors, scheme } = useTheme();
  const router = useRouter();
  const { checking, catalog, reload } = useShell();
  if (checking.kind === "refused") return null;
  // F-25-3: while the count is on its way, draw the strip only for someone whose catalog has Checking (a Site Supervisor
  // without Checking saw an empty strip until the website's 403 came)
  if (checking.kind === "loading" && !(catalog.kind === "ok" && hasChecking(catalog.data))) return null;
  if (checking.kind === "line") return <Problem testID="checking-strip-error" line={checking.line} onAgain={reload} />;
  const ink = colors.onSurface;
  const top = checking.kind === "ok" ? checking.data.types.filter((t) => t.count > 0).slice(0, 3) : [];
  return (
    <Press testID="checking-strip" onPress={() => router.navigate({ pathname: "/checking", params: { all: String(Date.now()) } })} style={[s.card, { borderColor: colors.rim, boxShadow: `0 8px 22px ${colors.bubbleGlow}` }]}>
      <LinearGradient
        colors={scheme === "light" ? [colors.meshTeal, colors.meshSky] : [colors.surfaceTertiary, colors.surfaceSecondary]}
        start={{ x: 0, y: 0 }}
        end={{ x: 1, y: 1 }}
        style={[StyleSheet.absoluteFill, s.round]}
      />
      <LinearGradient colors={["transparent", colors.bubbleSheenA, colors.bubbleSheenB]} start={{ x: 0.2, y: 0 }} end={{ x: 1, y: 1 }} style={[StyleSheet.absoluteFill, s.round]} />
      <View style={s.body}>
        <Txt v="small" color={colors.muted}>
          Checking me baaki
        </Txt>
        <Txt v="number" color={ink} testID="checking-total">
          {checking.kind === "ok" ? indian(checking.data.total) : " "}
        </Txt>
        <Txt v="small" color={colors.muted} lines={1} testID="checking-types">
          {top.map((t) => `${t.name} ${indian(t.count)}`).join(", ")}
        </Txt>
      </View>
      <View>
        <ChevronRight size={24} color={ink} />
      </View>
    </Press>
  );
}

const s = StyleSheet.create({
  card: { borderRadius: radius.lg, borderWidth: 1, padding: space.lg, flexDirection: "row", alignItems: "center", overflow: "hidden", minHeight: 112 },
  round: { borderRadius: radius.lg },
  body: { flex: 1, gap: 2 },
});
