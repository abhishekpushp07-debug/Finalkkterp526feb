import { useEffect, useRef, useState } from "react";
import { Pressable, ScrollView, StyleSheet, View } from "react-native";
import Animated, { useAnimatedStyle, useSharedValue, withSpring } from "react-native-reanimated";

import { radius, space, useTheme } from "@/src/theme";
import { Lens } from "@/src/ui/glass/Lens";
import { LIQUID, Track, useLiquid } from "@/src/ui/glass/Material";
import { Txt } from "@/src/ui/Txt";

export type Frame = { x: number; w: number };

export function SlidingBubble({ frame, top, height, tint }: { frame: Frame | undefined; top: number; height: number; tint?: string }) {
  const { colors } = useTheme();
  const liquid = useLiquid();
  const x = useSharedValue(0);
  const w = useSharedValue(0);
  const sx = useSharedValue(1);
  const sy = useSharedValue(1);
  const placed = useRef(false);
  const fx = frame?.x;
  const fw = frame?.w;
  useEffect(() => {
    if (fx === undefined || fw === undefined) return;
    if (!placed.current || liquid.still) {
      placed.current = true;
      x.set(fx);
      w.set(fw);
      return;
    }
    liquid.go(x, fx, sx, sy);
    w.set(withSpring(fw, LIQUID));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fx, fw, liquid.still, x, w, sx, sy]);
  const look = useAnimatedStyle(() => ({ width: w.value, transform: [{ translateX: x.value }, { scaleX: sx.value }, { scaleY: sy.value }] }));
  const shape = { top, height, borderRadius: height / 2 };
  // M-2 lens travelling with M-3 liquid stretch (REQ-281, REQ-282).
  return (
    <Animated.View pointerEvents="none" style={[s.bubble, shape, { opacity: frame ? 1 : 0, boxShadow: colors.lensShadow }, look]}>
      <Lens width={fw ?? height} height={height} selected tint={tint} />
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
      <View style={s.seg}>
        <Track radius={21} />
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
  bubble: { position: "absolute", left: 0 },
  row: { height: 56, flexGrow: 0 },
  rowInner: { height: 56, alignItems: "center", gap: space.sm, paddingHorizontal: space.lg },
  chip: { height: 36, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", flexShrink: 0, flexDirection: "row", alignItems: "center", gap: 6 },
  count: { fontVariant: ["tabular-nums"] },
  segWrap: { height: 52, paddingHorizontal: space.lg, justifyContent: "center" },
  seg: { height: 42, borderRadius: 21, flexDirection: "row", padding: 3 },
  segItem: { flex: 1, alignItems: "center", justifyContent: "center", height: 34 },
});
