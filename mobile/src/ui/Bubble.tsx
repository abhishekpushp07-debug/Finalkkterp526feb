import { useEffect, useRef, useState } from "react";
import { Pressable, ScrollView, StyleSheet, View } from "react-native";
import Animated, { Easing, useAnimatedStyle, useReducedMotion, useSharedValue, withSequence, withTiming } from "react-native-reanimated";

import { font, radius, space, useTheme } from "@/src/theme";
import { Droplet } from "@/src/ui/glass/Droplet";
import { Mag } from "@/src/ui/glass/Mag";
import { Track } from "@/src/ui/glass/Material"; import { useShown } from "@/src/ui/glass/useShown";
import { IrisRim } from "@/src/ui/flux/Iris";
import { Txt } from "@/src/ui/Txt";

export type Frame = { x: number; w: number };

/** Phase 79 REQ-1240 / 1241 (ref 1): the droplet lens glides on one 260 ms curve with a soft stretch; reduce-motion = it jumps. */
const GLIDE = { duration: 260, easing: Easing.bezier(0.3, 1.2, 0.6, 1) };
const grow = (f: Frame | undefined) => f && { x: f.x - 6, w: f.w + 12 }; // the lens is wider than its word, which it magnifies
const stretch = (k: number) => withSequence(withTiming(k, { duration: 100 }), withTiming(1, { duration: 160 }));

export function SlidingBubble({ frame, top, height, tint, round, testID }: { frame: Frame | undefined; top: number; height: number; tint?: string; round?: boolean; testID?: string }) {
  const { colors, scheme } = useTheme();
  const still = useReducedMotion();
  const x = useSharedValue(0);
  const w = useSharedValue(0);
  const sx = useSharedValue(1);
  const sy = useSharedValue(1);
  const placed = useRef(false);
  const fx = frame && (round ? frame.x + frame.w / 2 - height / 2 : frame.x);
  const fw = frame && (round ? height : frame.w);
  useEffect(() => {
    if (fx === undefined || fw === undefined) return;
    if (!placed.current || still) {
      placed.current = true;
      x.set(fx); w.set(fw);
      return;
    }
    x.set(withTiming(fx, GLIDE));
    w.set(withTiming(fw, GLIDE));
    sx.set(stretch(1.14)); sy.set(stretch(0.9));
  }, [fx, fw, still, x, w, sx, sy]);
  const look = useAnimatedStyle(() => ({ width: w.value, transform: [{ translateX: x.value }, { scaleX: sx.value }, { scaleY: sy.value }] }));
  return (
    <Animated.View testID={testID} pointerEvents="none" style={[s.bubble, { top, height, borderRadius: height / 2, opacity: frame ? 1 : 0, boxShadow: scheme === "light" ? "0 9px 18px rgba(15,39,51,0.24), 0 2px 4px rgba(15,39,51,0.14)" : "0 10px 22px rgba(0,0,0,0.6), 0 0 18px rgba(120,190,255,0.28)" }, look]}>
      <Droplet width={fw ?? height} height={height} tint={tint} />
    </Animated.View>
  );
}

type Item = { key: string; label: string; count?: string };
type TabsProps = { items: Item[]; value: string; onChange: (key: string) => void; testPrefix: string; heavy?: boolean };

export function LiquidTabs({ items, value: given, onChange, testPrefix, heavy }: TabsProps) {
  const { colors } = useTheme();
  const [value, pick] = useShown(given, onChange, heavy);
  const [frames, setFrames] = useState<Record<string, Frame>>({});
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} style={s.row} contentContainerStyle={s.rowInner}>
      <View style={s.rail}>
        <Track radius={22} seg />
        <SlidingBubble frame={grow(frames[value])} top={-8} height={60} testID={`lens-${testPrefix}`} />
        {items.map((it, i) => {
          const on = it.key === value;
          const cut = i > 0 && !on && items[i - 1].key !== value;
          return (
            <Pressable
              key={`${it.key}-${i}`}
              testID={`${testPrefix}-${it.key}`}
              accessibilityRole="tab"
              hitSlop={4}
              accessibilityState={{ selected: on }}
              aria-selected={on}
              onLayout={(e) => setFrames((f) => ({ ...f, [it.key]: { x: e.nativeEvent.layout.x, w: e.nativeEvent.layout.width } }))}
              onPress={() => pick(it.key)}
              style={[s.chip, cut && { borderLeftWidth: StyleSheet.hairlineWidth, borderLeftColor: colors.borderStrong }]}
            >
              <Mag on={on}>
                <Txt v="caption" color={on ? colors.onSurface : colors.inactive} style={s.even}>
                  {it.label}
                </Txt>
              </Mag>
              {it.count !== undefined ? (
                <Txt v="label" color={on ? colors.teal : colors.onSurfaceTertiary} testID={`${testPrefix}-${it.key}-count`} style={s.count}>
                  {it.count}
                </Txt>
              ) : null}
            </Pressable>
          );
        })}
      </View>
    </ScrollView>
  );
}

export function Segmented({ items, value: given, onChange, testPrefix, heavy }: TabsProps) {
  const { colors } = useTheme();
  const [value, pick] = useShown(given, onChange, heavy);
  const [frames, setFrames] = useState<Record<string, Frame>>({});
  const [segW, setSegW] = useState(0);
  return (
    <View style={s.segWrap}>
      <View style={s.seg} onLayout={(e) => setSegW(e.nativeEvent.layout.width)}>
        <Track radius={21} seg />
        <IrisRim width={segW} height={42} radius={21} stroke={1} />
        <SlidingBubble frame={grow(frames[value])} top={-8} height={58} testID={`lens-${testPrefix}`} />
        {items.map((it) => {
          const on = it.key === value;
          return (
            <Pressable
              key={it.key}
              testID={`${testPrefix}-${it.key}`}
              accessibilityRole="tab"
              accessibilityState={{ selected: on }}
              aria-selected={on}
              hitSlop={{ top: 5, bottom: 5 }}
              onLayout={(e) => setFrames((f) => ({ ...f, [it.key]: { x: e.nativeEvent.layout.x, w: e.nativeEvent.layout.width } }))}
              onPress={() => pick(it.key)}
              style={s.segItem}
            >
              <Mag on={on}>
                <Txt v="caption" color={on ? colors.onSurface : colors.inactive} style={on ? s.onLabel : undefined}>
                  {it.label}
                </Txt>
              </Mag>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  onLabel: { fontFamily: font("Bold") },
  even: { fontFamily: font("SemiBold") }, // one weight for every chip of a sliding row: choosing never re-sizes a chip under the lens
  bubble: { position: "absolute", left: 0 },
  row: { height: 60, flexGrow: 0 },
  rowInner: { height: 60, alignItems: "center", paddingHorizontal: space.lg },
  rail: { height: 44, borderRadius: radius.pill, flexDirection: "row", alignItems: "center", paddingHorizontal: 4 },
  chip: { height: 36, paddingHorizontal: space.lg, justifyContent: "center", flexShrink: 0, flexDirection: "row", alignItems: "center", gap: 6 },
  count: { fontVariant: ["tabular-nums"] },
  segWrap: { height: 52, paddingHorizontal: space.lg, justifyContent: "center" },
  seg: { height: 42, borderRadius: 21, flexDirection: "row", padding: 3 },
  segItem: { flex: 1, alignItems: "center", justifyContent: "center", height: 34 },
});
