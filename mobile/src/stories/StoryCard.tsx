import { LinearGradient } from "expo-linear-gradient";
import { ChevronRight } from "lucide-react-native";
import { StyleSheet, View } from "react-native";
// The gesture-aware Pressable: a story swipe cancels the press, so a card never opens at the end of a swipe.
import { Pressable } from "react-native-gesture-handler";

import { radius, space, useTheme } from "@/src/theme";
import { Txt } from "@/src/ui/Txt";

type Props = { name: string; about: string; needs: string[]; onPress: () => void; testID: string };

/** A large lucid glass card for one report; pressing shows a faint rose rim. */
export function StoryCard({ name, about, needs, onPress, testID }: Props) {
  const { colors, scheme } = useTheme();
  return (
    <Pressable
      testID={testID}
      accessibilityRole="button"
      accessibilityLabel={name}
      onPress={onPress}
      style={({ pressed }) => [
        s.card,
        {
          backgroundColor: colors.surfaceSecondary,
          borderColor: pressed ? colors.roseRim : colors.rim,
          boxShadow: pressed ? `0 0 18px ${colors.bubbleGlow}` : scheme === "dark" ? "0 8px 22px rgba(0,0,0,0.35)" : "0 8px 22px rgba(15,39,51,0.07)",
          transform: [{ scale: pressed ? 0.985 : 1 }],
        },
      ]}
    >
      <LinearGradient pointerEvents="none" colors={[colors.rimSoft, "transparent"]} end={{ x: 0.5, y: 0.6 }} style={[StyleSheet.absoluteFill, s.round]} />
      {/* 1 dp bright rim along the top edge. */}
      <View pointerEvents="none" style={[s.edge, { backgroundColor: colors.gloss }]} />
      <View style={s.text}>
        <Txt v="card" lines={2}>
          {name}
        </Txt>
        {about ? (
          <Txt v="small" muted lines={2}>
            {about}
          </Txt>
        ) : null}
        {needs.length ? (
          <View style={[s.needs, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
            <Txt v="caption" color={colors.roseInk} lines={1} testID={`${testID}-needs`}>
              {`needs ${needs.join(", ")}`}
            </Txt>
          </View>
        ) : null}
      </View>
      <ChevronRight size={18} color={colors.muted} />
    </Pressable>
  );
}

const s = StyleSheet.create({
  card: { minHeight: 88, borderRadius: radius.lg, borderWidth: 1, paddingHorizontal: space.lg, paddingVertical: space.lg, flexDirection: "row", alignItems: "center", gap: space.md },
  round: { borderRadius: radius.lg },
  edge: { position: "absolute", top: 0, left: radius.lg, right: radius.lg, height: 1, opacity: 0.9 },
  text: { flex: 1, gap: space.xs },
  needs: { alignSelf: "flex-start", height: 24, paddingHorizontal: space.sm, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", marginTop: 2 },
});
