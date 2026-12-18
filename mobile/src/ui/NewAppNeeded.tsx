import { StyleSheet, View } from "react-native";
import Animated, { FadeIn } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { motion, radius, space, useTheme, gutter } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Silk } from "@/src/ui/glass/Silk";
import { LiquidFill } from "@/src/ui/Liquid";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** D-43: the website speaks a guide / pipeline this app cannot read. One calm Flux screen; nothing else opens. The
 * website's own `detail` is shown when it sent one; "Phir se dekho" asks /version again. */
export function NewAppNeeded({ detail, busy, onAgain }: { detail?: string | null; busy: boolean; onAgain: () => void }) {
  const { colors } = useTheme();
  const top = useSafeAreaInsets().top;
  return (
    <View testID="new-app" style={[s.root, { paddingTop: top + space.xxl }]}>
      <Silk />
      <Animated.View entering={FadeIn.duration(motion.slow)}>
        <GlassCard testID="new-app-card" style={s.card}>
          <Txt v="title" testID="new-app-title">
            Naya app chahiye
          </Txt>
          <Txt v="body" muted testID="new-app-line">
            {detail || "Website ab naye tareeke se baat karti hai. Is app ka naya version lagao, phir sab pehle jaisa chalega."}
          </Txt>
          <Press testID="new-app-again" label="Phir se dekho" squish state={{ disabled: busy }} onPress={busy ? undefined : onAgain} style={[s.again, { borderColor: colors.rim }]}>
            <LiquidFill round={22} />
            <Txt v="label" color={colors.ink}>
              {busy ? "Dekh rahe hain…" : "Phir se dekho"}
            </Txt>
          </Press>
        </GlassCard>
      </Animated.View>
    </View>
  );
}

const s = StyleSheet.create({
  root: { flex: 1, paddingHorizontal: gutter },
  card: { padding: space.xl, gap: space.md, alignItems: "flex-start" },
  again: { height: 44, paddingHorizontal: space.xl, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", overflow: "hidden", marginTop: space.sm },
});
