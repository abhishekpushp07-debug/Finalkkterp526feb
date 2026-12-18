import { LinearGradient } from "expo-linear-gradient";
import { useRouter } from "expo-router";
import { ScrollView, StyleSheet, useWindowDimensions, View } from "react-native";
import Animated, { FadeInDown, interpolate, type SharedValue, useAnimatedStyle, useReducedMotion } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { needsOf, type ShownStory } from "@/src/content";
import { StoryCard } from "@/src/stories/StoryCard";
import { radius, space, tones, useTheme } from "@/src/theme";
import { Mesh } from "@/src/ui/Mesh";
import { ToneBubble } from "@/src/ui/ToneBubble";
import { Txt } from "@/src/ui/Txt";

type Props = { shown: ShownStory; index: number; pos: SharedValue<number>; top: number; current: boolean; onTop: (top: boolean) => void };

/** One module of the story viewer; it slides with a slight liquid scale and rounding while it moves, or cross-fades with reduce-motion. */
export function StoryPage({ shown, index, pos, top, current, onTop }: Props) {
  const router = useRouter();
  const { colors, scheme } = useTheme();
  const { width, height } = useWindowDimensions();
  const insets = useSafeAreaInsets();
  const still = useReducedMotion();
  const { story, reports } = shown;
  const tint = tones[scheme][story.tone];

  const look = useAnimatedStyle(() => {
    const d = index - pos.value;
    const far = Math.min(1, Math.abs(d));
    if (still) return { opacity: 1 - far, transform: [{ translateX: 0 }, { scale: 1 }], borderRadius: 0 };
    return { opacity: 1, transform: [{ translateX: d * width }, { scale: interpolate(far, [0, 1], [1, 0.9]) }], borderRadius: interpolate(far, [0, 1], [0, 32]) };
  });

  return (
    <Animated.View testID={`story-page-${story.key}`} pointerEvents={current ? "auto" : "none"} style={[StyleSheet.absoluteFill, s.page, look]}>
      <Mesh tint={tint} />
      {/* The module's tint is strongest at the top and fades down. */}
      <LinearGradient pointerEvents="none" colors={[`${tint}${scheme === "light" ? "3D" : "33"}`, `${tint}12`, "transparent"]} locations={[0, 0.35, 1]} style={[s.wash, { height: height * 0.6 }]} />
      <ScrollView
        testID={`story-page-${story.key}-scroll`}
        scrollEventThrottle={32}
        onScroll={(e) => current && onTop(e.nativeEvent.contentOffset.y <= 2)}
        contentContainerStyle={{ paddingTop: top, paddingBottom: insets.bottom + space.xxl, paddingHorizontal: space.xl, gap: space.md }}
      >
        <View style={s.head} testID={`story-head-${story.key}`}>
          <View style={[s.bubble, { boxShadow: `0 0 28px ${colors.bubbleGlow}, 0 10px 24px ${scheme === "dark" ? "rgba(0,0,0,0.35)" : "rgba(15,39,51,0.1)"}` }]}>
            <ToneBubble icon={story.icon} tone={story.tone} size={BUBBLE} shadow={false} />
          </View>
          <Txt v="display" style={[s.name, { textShadowColor: colors.surface, textShadowRadius: 14 }]} testID={`story-name-${story.key}`}>
            {story.name}
          </Txt>
          <Txt v="caption" muted testID={`story-count-${story.key}`}>
            {reports.length === 1 ? "1 report" : `${reports.length} reports`}
          </Txt>
        </View>
        {reports.map((r, i) => (
          <Animated.View key={r.id} entering={still || !current ? undefined : FadeInDown.delay(Math.min(i, 8) * 35).duration(240)}>
            <StoryCard testID={`story-card-${r.id}`} name={r.name} about={r.about} needs={needsOf(r)} onPress={() => router.push(`/report/${r.id}`)} />
          </Animated.View>
        ))}
      </ScrollView>
    </Animated.View>
  );
}

const BUBBLE = 84;

const s = StyleSheet.create({
  page: { overflow: "hidden" },
  head: { alignItems: "center", gap: space.xs, paddingTop: space.md, paddingBottom: space.lg },
  bubble: { width: BUBBLE, height: BUBBLE, borderRadius: BUBBLE / 2, marginBottom: space.sm },
  wash: { position: "absolute", top: 0, left: 0, right: 0 },
  name: { textAlign: "center" },
  card: { borderRadius: radius.lg },
});
