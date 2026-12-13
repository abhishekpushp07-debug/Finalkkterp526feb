import { LinearGradient } from "expo-linear-gradient";
import { useEffect, useRef, useState } from "react";
import { Pressable, ScrollView, StyleSheet, View } from "react-native";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSequence, withSpring, withTiming } from "react-native-reanimated";

import { motion, radius, space, useTheme } from "@/src/theme";
import { Txt } from "@/src/ui/Txt";

export type Frame = { x: number; w: number };

export function SlidingBubble({ frame, top, height }: { frame: Frame | undefined; top: number; height: number }) {
  const { colors, scheme } = useTheme();
  const still = useReducedMotion();
  const x = useSharedValue(0);
  const w = useSharedValue(0);
  const stretch = useSharedValue(1);
  const placed = useRef(false);
  const fx = frame?.x;
  const fw = frame?.w;
  useEffect(() => {
    if (fx === undefined || fw === undefined) return;
    if (!placed.current || still) {
      placed.current = true;
      x.set(fx);
      w.set(fw);
      return;
    }
    x.set(withSpring(fx, motion.spring));
    w.set(withSpring(fw, motion.spring));
    stretch.set(withSequence(withTiming(1.1, { duration: motion.fast }), withSpring(1, motion.spring)));
  }, [fx, fw, still, x, w, stretch]);
  const look = useAnimatedStyle(() => ({ width: w.value, transform: [{ translateX: x.value }, { scaleX: stretch.value }] }));
  const shape = { top, height, borderRadius: height / 2 };
  return (
    <Animated.View
      pointerEvents="none"
      style={[
        s.bubble,
        shape,
        {
          opacity: frame ? 1 : 0,
          backgroundColor: colors.bubble,
          borderColor: colors.bubbleRim,
          boxShadow: `0 0 16px ${colors.bubbleGlow}, 0 3px 10px ${scheme === "dark" ? "rgba(0,0,0,0.35)" : "rgba(15,39,51,0.08)"}`,
        },
        look,
      ]}
    >
      <LinearGradient colors={[colors.bubbleSheenA, "transparent", colors.bubbleSheenB]} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={StyleSheet.absoluteFill} />
      {/* The lens: a bright curved top half and a faint light line along the bottom, like a glossy capsule. */}
      <LinearGradient colors={[colors.gloss, "transparent"]} locations={[0, 0.55]} start={{ x: 0.5, y: 0 }} end={{ x: 0.5, y: 1 }} style={[s.lens, { borderRadius: height / 2 }]} />
      <View style={[s.under, { backgroundColor: colors.gloss, borderRadius: height / 2 }]} />
    </Animated.View>
  );
}

type Item = { key: string; label: string; count?: string };
type TabsProps = { items: Item[]; value: string; onChange: (key: string) => void; testPrefix: string };

export function LiquidTabs({ items, value, onChange, testPrefix }: TabsProps) {
  const { colors } = useTheme();
  const [frames, setFrames] = useState<Record<string, Frame>>({});
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} style={s.row} contentContainerStyle={s.rowInner}>
      <SlidingBubble frame={frames[value]} top={10} height={36} />
      {items.map((it, i) => {
        const on = it.key === value;
        return (
          <Pressable
            key={`${it.key}-${i}`}
            testID={`${testPrefix}-${it.key}`}
            accessibilityRole="tab"
            hitSlop={4}
            accessibilityState={{ selected: on }}
            onLayout={(e) => {
              const { x, width } = e.nativeEvent.layout;
              setFrames((f) => ({ ...f, [it.key]: { x, w: width } }));
            }}
            onPress={() => onChange(it.key)}
            style={[s.chip, { backgroundColor: on ? "transparent" : colors.surfaceTertiary, borderColor: on ? "transparent" : colors.rim }]}
          >
            <Txt v="label" color={on ? colors.onSurface : colors.muted}>
              {it.label}
            </Txt>
            {it.count !== undefined ? (
              <Txt v="label" color={on ? colors.teal : colors.onSurfaceTertiary} testID={`${testPrefix}-${it.key}-count`} style={s.count}>
                {it.count}
              </Txt>
            ) : null}
          </Pressable>
        );
      })}
    </ScrollView>
  );
}

export function Segmented({ items, value, onChange, testPrefix }: TabsProps) {
  const { colors } = useTheme();
  const [frames, setFrames] = useState<Record<string, Frame>>({});
  return (
    <View style={s.segWrap}>
      <View style={[s.seg, { backgroundColor: colors.track, borderColor: colors.trackRim, boxShadow: colors.trackShade }]}>
        <SlidingBubble frame={frames[value]} top={3} height={34} />
        {items.map((it) => {
          const on = it.key === value;
          return (
            <Pressable
              key={it.key}
              testID={`${testPrefix}-${it.key}`}
              accessibilityRole="tab"
              accessibilityState={{ selected: on }}
              onLayout={(e) => {
                const { x, width } = e.nativeEvent.layout;
                setFrames((f) => ({ ...f, [it.key]: { x, w: width } }));
              }}
              onPress={() => onChange(it.key)}
              style={s.segItem}
            >
              <Txt v="label" color={on ? colors.onSurface : colors.muted}>
                {it.label}
              </Txt>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  bubble: { position: "absolute", left: 0, borderWidth: 1, overflow: "hidden" },
  lens: { position: "absolute", top: 1, left: "6%", right: "6%", height: "62%", opacity: 0.9 },
  under: { position: "absolute", bottom: 2, left: "22%", right: "22%", height: 1.5, opacity: 0.35 },
  row: { height: 56, flexGrow: 0 },
  rowInner: { height: 56, alignItems: "center", gap: space.sm, paddingHorizontal: space.lg },
  chip: { height: 36, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", flexShrink: 0, flexDirection: "row", alignItems: "center", gap: 6 },
  count: { fontVariant: ["tabular-nums"] },
  segWrap: { height: 52, paddingHorizontal: space.lg, justifyContent: "center" },
  seg: { height: 42, borderRadius: 21, borderWidth: 1, flexDirection: "row", padding: 3 },
  segItem: { flex: 1, alignItems: "center", justifyContent: "center", height: 34 },
});
