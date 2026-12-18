import { useLocalSearchParams, useRouter } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { X } from "@/src/icons";
import { useEffect, useMemo, useRef, useState } from "react";
import { StyleSheet, useWindowDimensions, View } from "react-native";
import { GestureDetector, Pressable, useCompetingGestures, usePanGesture } from "react-native-gesture-handler";
import Animated, { ReduceMotion, useAnimatedStyle, useReducedMotion, useSharedValue, withSpring, withTiming } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { scheduleOnRN } from "react-native-worklets";

import { shownStories } from "@/src/content";
import { useShell } from "@/src/shell";
import { Segments } from "@/src/stories/Segments";
import { StoryPage } from "@/src/stories/StoryPage";
import { markViewed } from "@/src/stories/viewed";
import { LITE, motion, space, useTheme } from "@/src/theme";
import { ease } from "@/src/motion";
import { takeZoom } from "@/src/ui/Morph";
import { Press } from "@/src/ui/Press";

const EDGE = 22;

/** Full-screen module stories: swipe or edge-tap left / right, swipe down or Back to close; never advances by itself (REQ-144..153). */
export default function StoryViewer() {
  const { key } = useLocalSearchParams<{ key: string }>();
  const router = useRouter();
  const { catalog } = useShell();
  const { colors, scheme } = useTheme();
  const { width, height } = useWindowDimensions();
  const insets = useSafeAreaInsets();
  const still = useReducedMotion();
  // Phase 59 pocket 7: open grows out of the tapped ring (reduce-motion / low-end: the router's fade only)
  const [zoom] = useState(() => (still || LITE ? null : takeZoom()));
  const opened = useSharedValue(zoom ? 0 : 1);
  useEffect(() => {
    if (zoom) opened.set(withTiming(1, { duration: 260, easing: ease }));
  }, [zoom, opened]);
  const grow = useAnimatedStyle(() => {
    const t = zoom ? opened.value : 1;
    const k = zoom ? Math.max(0.08, zoom.w / width) : 1;
    const dx = zoom ? zoom.x + zoom.w / 2 - width / 2 : 0;
    const dy = zoom ? zoom.y + zoom.h / 2 - height / 2 : 0;
    return { opacity: Math.min(1, t * 1.6), transform: [{ translateX: dx * (1 - t) }, { translateY: dy * (1 - t) }, { scale: k + (1 - k) * t }] };
  });
  const stories = useMemo(() => (catalog.kind === "ok" ? shownStories(catalog.data) : []), [catalog]);
  // Until the person moves, the viewer sits on the asked module (also when /catalog arrives after a cold open).
  const asked = Math.max(0, stories.findIndex((st) => st.story.key === key));
  const [chosen, setChosen] = useState<number | null>(null);
  const at = chosen ?? asked;
  const [atTop, setAtTop] = useState(true);
  const topRef = useRef(true);
  const atRef = useRef(at);
  const cur = useSharedValue(at);
  const pos = useSharedValue(at);
  const drop = useSharedValue(0);
  const last = stories.length - 1;
  const lastSV = useSharedValue(last);
  useEffect(() => {
    atRef.current = at;
    if (chosen !== null) return;
    cur.set(at);
    pos.set(at);
  }, [at, chosen, cur, pos]);
  useEffect(() => {
    lastSV.set(last);
  }, [last, lastSV]);
  const shownKey = stories[at]?.story.key;

  useEffect(() => {
    if (!shownKey) return;
    markViewed(shownKey);
    // The address follows the module shown, so a reload or a shared link opens the same one.
    if (shownKey !== key) router.setParams({ key: shownKey });
  }, [shownKey, key, router]);

  const close = () => (router.canGoBack() ? router.back() : router.replace("/home"));
  const settle = (next: number) => {
    // With reduce-motion the modules cross-fade (REQ-153): a short fade, never skipped by Reanimated's own reduce-motion rule.
    pos.set(still ? withTiming(next, { duration: 200, reduceMotion: ReduceMotion.Never }) : withSpring(next, motion.spring));
  };
  const go = (step: number) => {
    const next = Math.min(last, Math.max(0, atRef.current + step));
    atRef.current = next;
    cur.set(next);
    setChosen(next);
    topRef.current = true;
    setAtTop(true);
    settle(next);
  };
  const onTop = (top: boolean) => {
    if (topRef.current === top) return;
    topRef.current = top;
    setAtTop(top);
  };

  const side = usePanGesture({
    activeOffsetX: [-12, 12],
    failOffsetY: [-14, 14],
    onUpdate: (e) => {
      if (still) return;
      const edge = (cur.value === 0 && e.translationX > 0) || (cur.value === lastSV.value && e.translationX < 0);
      pos.set(cur.value - (e.translationX / width) * (edge ? 0.25 : 1));
    },
    onDeactivate: (e) => {
      const step = e.translationX < -width * 0.2 || e.velocityX < -600 ? 1 : e.translationX > width * 0.2 || e.velocityX > 600 ? -1 : 0;
      scheduleOnRN(go, step);
    },
  });
  const down = usePanGesture({
    enabled: atTop,
    activeOffsetY: 14,
    failOffsetY: -10,
    failOffsetX: [-16, 16],
    onUpdate: (e) => {
      drop.set(Math.max(0, e.translationY));
    },
    onDeactivate: (e) => {
      if (e.translationY > 120 || e.velocityY > 900) drop.set(withTiming(height, { duration: still ? 0 : motion.base }, () => scheduleOnRN(close)));
      else drop.set(withSpring(0, motion.spring));
    },
  });
  const gesture = useCompetingGestures(side, down);

  const behind = useAnimatedStyle(() => ({ opacity: 1 - Math.min(1, drop.value / (height * 0.6)) }));
  const follow = useAnimatedStyle(() => {
    const k = Math.min(1, drop.value / height);
    return { transform: [{ translateY: drop.value }, { scale: 1 - k * 0.14 }], borderRadius: Math.min(36, drop.value / 3), opacity: 1 - k * 0.4 };
  });

  const top = insets.top + space.md + 4 + space.md + 44 + space.sm;
  return (
    <View style={s.root} testID="story-viewer">
      <StatusBar style={scheme === "dark" ? "light" : "dark"} />
      <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, { backgroundColor: colors.surface }, behind]} />
      <GestureDetector gesture={gesture}>
        <Animated.View style={[s.root, grow]}>
        <Animated.View style={[s.root, s.clip, follow]}>
          {stories.map((shown, i) =>
            Math.abs(i - at) <= 1 ? <StoryPage key={shown.story.key} shown={shown} index={i} pos={pos} top={top} current={i === at} onTop={onTop} /> : null,
          )}
          <View style={[s.chrome, { paddingTop: insets.top + space.md }]} pointerEvents="box-none">
            <Segments count={stories.length} at={at} />
            <View style={s.bar} pointerEvents="box-none">
              <Press testID="story-close" label="Close" slop={6} onPress={close} style={[s.close, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
                <X size={20} color={colors.onSurface} />
              </Press>
            </View>
          </View>
          <Pressable testID="story-edge-left" accessibilityLabel="Previous" onPress={() => go(-1)} style={[s.edge, s.left, { top }]} />
          <Pressable testID="story-edge-right" accessibilityLabel="Next" onPress={() => go(1)} style={[s.edge, s.right, { top }]} />
        </Animated.View>
        </Animated.View>
      </GestureDetector>
    </View>
  );
}

const s = StyleSheet.create({
  root: { flex: 1 },
  clip: { overflow: "hidden" },
  chrome: { position: "absolute", left: 0, right: 0, top: 0, paddingHorizontal: space.md, gap: space.md },
  bar: { flexDirection: "row", justifyContent: "flex-end" },
  close: { width: 44, height: 44, borderRadius: 22, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  edge: { position: "absolute", bottom: 0, width: EDGE },
  left: { left: 0 },
  right: { right: 0 },
});
