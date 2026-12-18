import { LinearGradient } from "expo-linear-gradient";
import { usePathname, useRouter } from "expo-router";
import { Banknote, House, ListChecks, type LucideIcon, ReceiptText } from "@/src/icons";
import { type ReactNode, useEffect, useState } from "react";
import { Pressable, StyleSheet, View } from "react-native";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSpring } from "react-native-reanimated";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { indian } from "@/src/format";
import { font, motion, space, useTheme } from "@/src/theme";
import { type Frame, SlidingBubble } from "@/src/ui/Bubble";
import { tintOf } from "@/src/ui/glass/Silk";
import { GlassBar, type Target } from "@/src/ui/Glass";
import { PlusBubble } from "@/src/ui/PlusBubble";
import { Txt } from "@/src/ui/Txt";

type Tab = { key: "home" | "bill" | "payment" | "checking"; label: string; icon: LucideIcon };

const LEFT: Tab[] = [
  { key: "home", label: "Home", icon: House },
  { key: "bill", label: "Bill", icon: ReceiptText },
];
const RIGHT: Tab[] = [
  { key: "payment", label: "Payment", icon: Banknote },
  { key: "checking", label: "Checking", icon: ListChecks },
];

export const BAR_HEIGHT = 64;

type Props = { badge: number; open: boolean; onPlus: () => void; target: Target };

/** Lens Tabs: the selected icon magnifies (1.15×) as the lens arrives; reduce-motion = it jumps. */
function Magnify({ on, children }: { on: boolean; children: ReactNode }) {
  const still = useReducedMotion();
  const k = useSharedValue(on ? 1.15 : 1);
  useEffect(() => {
    k.set(still ? (on ? 1.15 : 1) : withSpring(on ? 1.15 : 1, motion.spring));
  }, [on, still, k]);
  const look = useAnimatedStyle(() => ({ transform: [{ scale: k.value }] }));
  return <Animated.View style={look}>{children}</Animated.View>;
}

export function BottomBar({ badge, open, onPlus, target }: Props) {
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const current = usePathname().slice(1);
  const [frames, setFrames] = useState<Record<string, Frame>>({});

  const tab = ({ key, label, icon: Icon }: Tab) => {
    const on = current === key;
    return (
      <Pressable
        key={key}
        testID={`tab-${key}`}
        accessibilityRole="tab"
        accessibilityState={{ selected: on }}
        aria-selected={on}
        accessibilityLabel={label}
        onPress={() => {
          if (open) onPlus();
          router.navigate(`/${key}`);
        }}
        onLayout={(e) => {
          const { x, width } = e.nativeEvent.layout;
          setFrames((f) => ({ ...f, [key]: { x: x + 4, w: width - 8 } }));
        }}
        style={s.tab}
      >
        <View>
          <Magnify on={on}>
            <Icon size={24} color={colors.onSurface} opacity={on ? 1 : 0.6} />
          </Magnify>
          {key === "checking" && badge > 0 ? (
            <View testID="tab-checking-badge" style={[s.badge, { backgroundColor: colors.badge, borderColor: colors.surface }]}>
              <Txt v="micro" color={colors.onBadge} style={s.badgeText}>
                {indian(badge)}
              </Txt>
            </View>
          ) : null}
        </View>
        {/* Phase 58 pocket 20: at a large font the label shrinks to its tab (one line) instead of running into the next */}
        <Txt v="caption" fit color={on ? colors.onSurface : colors.inactive} style={[s.label, { fontFamily: font(on ? "SemiBold" : "Medium") }]}>
          {label}
        </Txt>
      </Pressable>
    );
  };

  const [half, setHalf] = useState({ left: 0, right: 0 });
  const raw = frames[current];
  return (
    <View style={s.wrap} pointerEvents="box-none">
      <GlassBar kind="bar" target={target} style={[s.bar, s.open, { paddingBottom: insets.bottom, borderTopColor: colors.rim }]}>
        <LinearGradient pointerEvents="none" colors={[colors.rimSoft, "transparent"]} style={s.shine} />
        <View pointerEvents="none" style={[s.hairline, { backgroundColor: colors.gloss }]} />
        <View style={s.row}>
          <SlidingBubble frame={raw && { x: raw.x + (RIGHT.some((t) => t.key === current) ? half.right : half.left), w: raw.w }} top={-8} height={BAR_HEIGHT - 2} tint={tintOf(colors, current)} round testID="tab-lens" />
          <View style={s.side} onLayout={(e) => setHalf((h) => ({ ...h, left: e.nativeEvent.layout.x }))}>
            {LEFT.map(tab)}
          </View>
          <View style={s.plusSlot} />
          <View style={s.side} onLayout={(e) => setHalf((h) => ({ ...h, right: e.nativeEvent.layout.x }))}>
            {RIGHT.map(tab)}
          </View>
        </View>
      </GlassBar>
      <View style={s.plus} pointerEvents="box-none">
        <PlusBubble open={open} onPress={onPlus} />
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { position: "absolute", left: 0, right: 0, bottom: 0 },
  bar: { borderTopWidth: StyleSheet.hairlineWidth },
  // The oversize lens bulges above the bar's top edge (Phase 28 Lens Tabs).
  open: { overflow: "visible" },
  shine: { position: "absolute", top: 0, left: 0, right: 0, height: 18 },
  hairline: { position: "absolute", top: 0, left: 0, right: 0, height: StyleSheet.hairlineWidth, opacity: 0.8 },
  row: { height: BAR_HEIGHT, flexDirection: "row", paddingHorizontal: space.sm },
  side: { flex: 2, flexDirection: "row" },
  plusSlot: { width: 80 },
  tab: { flex: 1, alignItems: "center", justifyContent: "center", gap: 2 },
  label: { alignSelf: "stretch", textAlign: "center" },
  badge: { position: "absolute", top: -9, right: -14, minWidth: 18, height: 18, borderRadius: 9, paddingHorizontal: 5, borderWidth: 1.5, alignItems: "center", justifyContent: "center" },
  badgeText: { letterSpacing: 0 },
  plus: { position: "absolute", top: -24, left: 0, right: 0, alignItems: "center" },
});
