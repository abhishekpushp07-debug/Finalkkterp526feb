import { useRouter } from "expo-router";
import { ChevronRight } from "lucide-react-native";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { type MastersAnswer, ordered } from "@/src/masters/data";
import { masterLook } from "@/src/masters/look";
import { useLoad } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { Frame } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { Empty } from "@/src/ui/Empty";
import { Problem } from "@/src/ui/Problem";
import { Bone } from "@/src/ui/Shimmer";
import { ToneBubble } from "@/src/ui/ToneBubble";
import { Txt } from "@/src/ui/Txt";

/** Profile → Masters: the masters the person may see, in the pipeline's order, as glass cards with each master's tone icon (REQ-176, REQ-193, REQ-210). */
export default function Masters() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const [masters, again] = useLoad<MastersAnswer>("/masters");
  const shown = masters.kind === "ok" ? ordered(masters.data).filter((m) => m.can.see) : [];
  return (
    <Frame testID="masters" title="Masters" sub={masters.kind === "ok" ? `${shown.length} masters` : undefined} back bottom={insets.bottom}>
      {masters.kind === "loading" ? [0, 1, 2, 3, 4].map((i) => <Bone key={i} style={s.bone} />) : null}
      {masters.kind === "line" || masters.kind === "refused" ? <Problem testID="masters-error" line={masters.line} onAgain={again} /> : null}
      {masters.kind === "ok" && shown.length === 0 ? <Empty testID="masters-none" line="Aapke right me koi master nahi hai" /> : null}
      {shown.map((m) => {
        const look = masterLook(m.key);
        return (
        <Press key={m.key} testID={`masters-${m.key}`} glow={radius.lg} onPress={() => router.push(`/master/${m.key}`)}>
          <GlassCard style={s.card}>
            <ToneBubble testID={`masters-${m.key}-icon`} icon={look.Icon} tone={look.tone} size={40} />
            <View style={s.grow}>
              <Txt v="card">{m.name}</Txt>
              <Txt v="caption" muted lines={2}>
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
        );
      })}
    </Frame>
  );
}

const s = StyleSheet.create({
  card: { minHeight: 68, paddingHorizontal: space.lg, paddingVertical: space.md, flexDirection: "row", alignItems: "center", gap: space.md, borderRadius: radius.lg },
  bone: { height: 68, borderRadius: radius.lg },
  grow: { flex: 1, gap: 2 },
});
