import { LinearGradient } from "expo-linear-gradient";
import { useRouter } from "expo-router";
import { ChevronRight } from "lucide-react-native";
import { StyleSheet, View } from "react-native";

import { indian } from "@/src/format";
import { useShell } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Problem } from "@/src/ui/Problem";
import { Txt } from "@/src/ui/Txt";

export function CheckingStrip() {
  const { colors, scheme } = useTheme();
  const router = useRouter();
  const { checking, reload } = useShell();
  if (checking.kind === "refused") return null;
  if (checking.kind === "line") return <Problem testID="checking-strip-error" line={checking.line} onAgain={reload} />;
  const ink = colors.onSurface;
  const top = checking.kind === "ok" ? checking.data.types.filter((t) => t.count > 0).slice(0, 3) : [];
  return (
    <Press testID="checking-strip" onPress={() => router.navigate("/checking")} style={[s.card, { borderColor: colors.rim, boxShadow: `0 8px 22px ${colors.bubbleGlow}` }]}>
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
        <ChevronRight size={22} color={ink} strokeWidth={2} />
      </View>
    </Press>
  );
}

const s = StyleSheet.create({
  card: { borderRadius: radius.lg, borderWidth: 1, padding: space.lg, flexDirection: "row", alignItems: "center", overflow: "hidden", minHeight: 112 },
  round: { borderRadius: radius.lg },
  body: { flex: 1, gap: 2 },
});
