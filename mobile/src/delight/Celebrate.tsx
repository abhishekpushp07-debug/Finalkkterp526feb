import { useCallback, useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withDelay, withSequence, withSpring, withTiming } from "react-native-reanimated";

import { judge } from "@/src/delight/cheerStore";
import { cheer } from "@/src/delight/haptic";
import { ListChecks } from "@/src/icons";
import { ease } from "@/src/motion";
import { useShell } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { Txt } from "@/src/ui/Txt";

const DROPS = 10;

/** Phase 81 REQ-1281: the website's Checking pending count became 0 → one droplet burst + "Sab check ho gaya" (once per company / website day). */
export function Celebrate() {
  const { checking, version } = useShell();
  const [on, setOn] = useState(0);
  const total = checking.kind === "ok" ? checking.data.total : null;
  const company = version.kind === "ok" ? (version.data.company?.code ?? "") : null;
  const day = version.kind === "ok" ? version.data.server_day : null;
  useEffect(() => {
    if (total === null || company === null || !day) return;
    let live = true;
    void judge(company, total, day).then((go) => live && go && setOn((n) => n + 1));
    return () => void (live = false);
  }, [total, company, day]);
  useEffect(() => {
    // Evidence on the web preview only (dev): play the burst without changing any website data.
    if (__DEV__) (globalThis as { __cheer81?: () => void }).__cheer81 = () => setOn((n) => n + 1);
  }, []);
  const off = useCallback(() => setOn(0), []);
  return on ? <Burst key={on} onDone={off} /> : null;
}

function Burst({ onDone }: { onDone: () => void }) {
  const { colors, scheme } = useTheme();
  const still = useReducedMotion();
  const t = useSharedValue(still ? 1 : 0);
  const pill = useSharedValue(still ? 1 : 0);
  useEffect(() => {
    cheer();
    if (!still) t.set(withTiming(1, { duration: 950, easing: ease }));
    pill.set(still ? 1 : withSequence(withSpring(1, { damping: 13, stiffness: 190 }), withDelay(1500, withTiming(0, { duration: 280 }))));
    // a plain timer ends it (no animation is left running): ~3 s, reduce-motion 2.2 s (shown and gone at once)
    const k = setTimeout(onDone, still ? 2200 : 3000);
    return () => clearTimeout(k);
  }, [still, t, pill, onDone]);
  const look = useAnimatedStyle(() => ({ opacity: Math.min(1, pill.value), transform: [{ scale: 0.7 + 0.3 * pill.value }] }));
  const glass = scheme === "dark" ? s.dark : s.light;
  return (
    <View pointerEvents="none" style={s.wrap} testID="celebrate">
      <View style={s.center}>
        {still ? null : Array.from({ length: DROPS }, (_, i) => <Drop key={i} i={i} t={t} tint={i % 2 ? colors.sky : colors.teal} />)}
        <Animated.View style={[s.pill, glass, { borderColor: colors.rim }, look]}>
          <ListChecks size={18} color={colors.teal} />
          <Txt v="label" testID="celebrate-line">
            Sab check ho gaya
          </Txt>
        </Animated.View>
      </View>
    </View>
  );
}

function Drop({ i, t, tint }: { i: number; t: { value: number }; tint: string }) {
  const a = (i / DROPS) * Math.PI * 2 - Math.PI / 2;
  const d = 92 + (i % 3) * 16;
  const size = 11 + (i % 3) * 4;
  const look = useAnimatedStyle(() => ({
    opacity: t.value < 0.02 ? 0 : 1 - t.value * t.value * t.value,
    transform: [{ translateX: Math.cos(a) * d * t.value }, { translateY: Math.sin(a) * d * t.value + 14 * t.value * t.value }, { scale: 1 - 0.35 * t.value }],
  }));
  return <Animated.View style={[s.drop, { width: size, height: size, borderRadius: size / 2, backgroundColor: tint }, look]} />;
}

const s = StyleSheet.create({
  wrap: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0, zIndex: 50 },
  center: { position: "absolute", top: "34%", left: 0, right: 0, alignItems: "center", justifyContent: "center" },
  pill: { flexDirection: "row", alignItems: "center", gap: space.sm, paddingHorizontal: space.xl, height: 52, borderRadius: radius.pill, borderWidth: 1 },
  light: { backgroundColor: "rgba(255,255,255,0.9)", boxShadow: "inset 0 1px 0 rgba(255,255,255,1), 0 12px 28px rgba(15,39,51,0.2)" },
  dark: { backgroundColor: "rgba(30,40,56,0.92)", boxShadow: "inset 0 1px 0 rgba(255,255,255,0.25), 0 12px 28px rgba(0,0,0,0.55), 0 0 18px rgba(150,200,255,0.2)" },
  drop: { position: "absolute", opacity: 0, borderWidth: 1, borderColor: "rgba(255,255,255,0.85)", boxShadow: "inset 0 2px 3px rgba(255,255,255,0.9), 0 3px 8px rgba(15,39,51,0.2)" },
});
