import { useEffect, useRef, useState } from "react";
import { Pressable, ScrollView, StyleSheet, View } from "react-native";
import Animated, { Easing, useAnimatedStyle, useSharedValue, withTiming } from "react-native-reanimated";

import { font, radius, space, useTheme } from "@/src/theme";
import { Lens } from "@/src/ui/glass/Lens";
import { Track, useLiquid } from "@/src/ui/glass/Material";
import { IrisRim } from "@/src/ui/flux/Iris";
import { Txt } from "@/src/ui/Txt";

export type Frame = { x: number; w: number };

/** Phase 28 Lens Tabs: an oversize lens (taller than its track) with the iridescent rim; `round` = a circle centred on the item. */
const TRAVEL = { duration: 420, easing: Easing.bezier(0.34, 1.3, 0.64, 1) };

export function SlidingBubble({ frame, top, height, tint, round, testID }: { frame: Frame | undefined; top: number; height: number; tint?: string; round?: boolean; testID?: string }) {
  const { colors } = useTheme();
  const liquid = useLiquid();
  const x = useSharedValue(0);
  const w = useSharedValue(0);
  const sx = useSharedValue(1);
  const sy = useSharedValue(1);
  const placed = useRef(false);
  const fx = frame && (round ? frame.x + frame.w / 2 - height / 2 : frame.x);
  const fw = frame && (round ? height : frame.w);
  useEffect(() => {
    if (fx === undefined || fw === undefined) return;
    if (!placed.current || liquid.still) {
      placed.current = true;
      x.set(fx);
      w.set(fw);
      return;
    }
    liquid.go(x, fx, sx, sy);
    // F-28d: the lens travels on a fixed 420 ms curve with one small overshoot (ease-out-back) and always ends
    // exactly on the selected item — a spring kept wobbling for ~2 s on the web.
    x.set(withTiming(fx, TRAVEL));
    w.set(withTiming(fw, TRAVEL));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fx, fw, liquid.still, x, w, sx, sy]);
  const look = useAnimatedStyle(() => ({ width: w.value, transform: [{ translateX: x.value }, { scaleX: sx.value }, { scaleY: sy.value }] }));
  const shape = { top, height, borderRadius: height / 2 };
  // M-2 lens travelling with M-3 liquid stretch (REQ-281, REQ-282).
  return (
    <Animated.View testID={testID} pointerEvents="none" style={[s.bubble, shape, { opacity: frame ? 1 : 0, boxShadow: colors.lensShadow }, look]}>
      {/* A faint chromatic halo under the lens (Phase 28 review). */}
      <View pointerEvents="none" style={[StyleSheet.absoluteFill, { borderRadius: height / 2, boxShadow: "0 6px 16px rgba(165,112,240,0.28), 0 0 12px rgba(150,224,255,0.28)" }]} />
      <Lens width={fw ?? height} height={height} selected tint={tint} iris />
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
      <SlidingBubble frame={frames[value]} top={7} height={42} />
      {items.map((it, i) => {
        const on = it.key === value;
        return (
          <Pressable
            key={`${it.key}-${i}`}
            testID={`${testPrefix}-${it.key}`}
            accessibilityRole="tab"
            hitSlop={4}
            accessibilityState={{ selected: on }}
            aria-selected={on}
            onLayout={(e) => {
              const { x, width } = e.nativeEvent.layout;
              setFrames((f) => ({ ...f, [it.key]: { x, w: width } }));
            }}
            onPress={() => onChange(it.key)}
            style={[s.chip, { backgroundColor: on ? "transparent" : colors.paneFill, borderColor: on ? "transparent" : colors.rim }]}
          >
            <Txt v="caption" color={on ? colors.onSurface : colors.inactive} style={on ? s.onLabel : undefined}>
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
  const [segW, setSegW] = useState(0);
  return (
    <View style={s.segWrap}>
      <View style={s.seg} onLayout={(e) => setSegW(e.nativeEvent.layout.width)}>
        <Track radius={21} />
        <IrisRim width={segW} height={42} radius={21} stroke={1} />
        <SlidingBubble frame={frames[value]} top={-3} height={48} />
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
              onLayout={(e) => {
                const { x, width } = e.nativeEvent.layout;
                setFrames((f) => ({ ...f, [it.key]: { x, w: width } }));
              }}
              onPress={() => onChange(it.key)}
              style={s.segItem}
            >
              <Txt v="caption" color={on ? colors.onSurface : colors.inactive} style={on ? s.onLabel : undefined}>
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
  // Phase 58: tab / segment words at Caption (they sit in 36 / 52 high pills; Body overflowed them at 200 %)
  onLabel: { fontFamily: font("SemiBold") },
  bubble: { position: "absolute", left: 0 },
  row: { height: 56, flexGrow: 0 },
  rowInner: { height: 56, alignItems: "center", gap: space.sm, paddingHorizontal: space.lg },
  chip: { height: 36, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", flexShrink: 0, flexDirection: "row", alignItems: "center", gap: 6 },
  count: { fontVariant: ["tabular-nums"] },
  segWrap: { height: 52, paddingHorizontal: space.lg, justifyContent: "center" },
  seg: { height: 42, borderRadius: 21, flexDirection: "row", padding: 3 },
  segItem: { flex: 1, alignItems: "center", justifyContent: "center", height: 34 },
});
