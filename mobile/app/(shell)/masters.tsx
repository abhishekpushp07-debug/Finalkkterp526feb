import { useRouter } from "expo-router";
import { ChevronRight } from "lucide-react-native";
import { ActivityIndicator, StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { type MastersAnswer, ordered } from "@/src/masters/data";
import { useLoad } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { Frame } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { Problem } from "@/src/ui/Problem";
import { Txt } from "@/src/ui/Txt";

/** Profile → Masters: the masters the person may see, in the pipeline's order, as glass cards (REQ-176, REQ-193). */
export default function Masters() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const [masters, again] = useLoad<MastersAnswer>("/masters");
  const shown = masters.kind === "ok" ? ordered(masters.data).filter((m) => m.can.see) : [];
  return (
    <Frame testID="masters" title="Masters" sub={masters.kind === "ok" ? `${shown.length} masters` : undefined} back bottom={insets.bottom}>
      {masters.kind === "loading" ? <ActivityIndicator color={colors.teal} /> : null}
      {masters.kind === "line" || masters.kind === "refused" ? <Problem testID="masters-error" line={masters.line} onAgain={again} /> : null}
      {masters.kind === "ok" && shown.length === 0 ? <Problem testID="masters-none" line="Aapke right me koi master nahi hai" /> : null}
      {shown.map((m) => (
        <Press key={m.key} testID={`masters-${m.key}`} onPress={() => router.push(`/master/${m.key}`)}>
          <GlassCard style={s.card}>
            <View style={[s.step, { backgroundColor: colors.bubble, borderColor: colors.bubbleRim, boxShadow: `0 0 12px ${colors.bubbleGlow}` }]}>
              <Txt v="label">{m.step > 0 ? m.step : "·"}</Txt>
            </View>
            <View style={s.grow}>
              <Txt v="card">{m.name}</Txt>
              <Txt v="caption" muted lines={1}>
                {m.website_place}
              </Txt>
            </View>
            {!m.can.add && !m.can.change ? (
              <Txt v="caption" muted>
                sirf dekhna
              </Txt>
            ) : null}
            <ChevronRight size={18} color={colors.muted} />
          </GlassCard>
        </Press>
      ))}
    </Frame>
  );
}

const s = StyleSheet.create({
  card: { minHeight: 68, paddingHorizontal: space.lg, paddingVertical: space.md, flexDirection: "row", alignItems: "center", gap: space.md, borderRadius: radius.lg },
  step: { width: 34, height: 34, borderRadius: 17, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  grow: { flex: 1, gap: 2 },
});
