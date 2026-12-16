import { useEffect, useId } from "react";
import { StyleSheet, useWindowDimensions, View } from "react-native";
import Animated, { cancelAnimation, Easing, type SharedValue, useAnimatedStyle, useSharedValue, withRepeat, withTiming } from "react-native-reanimated";
import Svg, { Defs, LinearGradient, Path, Stop } from "react-native-svg";

import { REFRACT } from "@/src/ui/glass/Lens";
import { IrisRim, irisOf, svgId } from "@/src/ui/flux/Iris";
import { Pearl } from "@/src/ui/flux/Pearl";

const INSET = 14;
const R = 30;
const DOT = 16;

/** The shared values the Darshan hold drives (D-25): `show` 0→1 after 300 ms, `level` 0→1 over the hold, `orbit` 0→1 once, `ripple` 0→1 at 2 s. */
export type HoldValues = { show: SharedValue<number>; level: SharedValue<number>; orbit: SharedValue<number>; ripple: SharedValue<number> };

export function useHoldValues(): HoldValues {
  return { show: useSharedValue(0), level: useSharedValue(0), orbit: useSharedValue(0), ripple: useSharedValue(0) };
}

/** A point on the rounded-rect rim at t (0…1, clockwise from the top-left corner's end). */
function rimPoint(t: number, w: number, h: number, r: number) {
  "worklet";
  const sx = w - 2 * r;
  const sy = h - 2 * r;
  const arc = (Math.PI * r) / 2;
  const total = 2 * sx + 2 * sy + 4 * arc;
  let d = (((t % 1) + 1) % 1) * total;
  const corner = (cx: number, cy: number, from: number, len: number) => {
    const a = from + (len / arc) * (Math.PI / 2);
    return { x: cx + r * Math.cos(a), y: cy + r * Math.sin(a) };
  };
  if (d < sx) return { x: r + d, y: 0 };
  d -= sx;
  if (d < arc) return corner(w - r, r, -Math.PI / 2, d);
  d -= arc;
  if (d < sy) return { x: w, y: r + d };
  d -= sy;
  if (d < arc) return corner(w - r, h - r, 0, d);
  d -= arc;
  if (d < sx) return { x: w - r - d, y: h };
  d -= sx;
  if (d < arc) return corner(r, h - r, Math.PI / 2, d);
  d -= arc;
  if (d < sy) return { x: 0, y: h - r - d };
  d -= sy;
  return corner(r, r, Math.PI, d);
}

/**
 * Pocket 9: the glass basin at the bottom of the Darshan frame. Invisible until `show` rises (after 300 ms of holding);
 * a wavy glowing liquid rises inside it, a pearl droplet runs once around its rim, a soft ripple plays at 2 s.
 * No icon, no text. Reduce-motion / Android 9–11: a flat surface and no orbit.
 */
export function HoldLiquid({ v, still }: { v: HoldValues; still: boolean }) {
  const { width, height } = useWindowDimensions();
  const id = svgId(useId());
  const W = width - INSET * 2;
  // Bottom strip only: the basin is capped at 18 % of the screen; nothing is drawn above it (deity stays clear).
  const H = Math.round(height * 0.18);
  const wavy = !still && REFRACT;
  const phase = useSharedValue(0);
  useEffect(() => {
    if (!wavy) return;
    phase.set(withRepeat(withTiming(Math.PI * 2, { duration: 1400, easing: Easing.linear }), -1, false));
    return () => cancelAnimation(phase);
  }, [wavy, phase]);
  // A static wave two periods wide; the liquid moves by transforms only (UI thread, also on the web).
  const AMP = wavy ? 6 : 0;
  const wave = (closed: boolean) => {
    let d = `M 0 ${AMP}`;
    for (let i = 1; i <= 32; i++) {
      const x = (W * 2 * i) / 32;
      d += ` L ${x} ${AMP + AMP * Math.sin((i / 32) * Math.PI * 8)}`;
    }
    return closed ? `${d} L ${W * 2} ${H + 2 * AMP} L 0 ${H + 2 * AMP} Z` : d;
  };
  const liquid = useAnimatedStyle(() => ({
    transform: [{ translateX: wavy ? -(phase.value / (Math.PI * 2)) * W : 0 }, { translateY: H - 4 - AMP - v.level.value * (H * 0.78) + (wavy ? 2 * Math.sin(phase.value * 0.5) : 0) }],
  }));
  const frame = useAnimatedStyle(() => ({ opacity: v.show.value }));
  const drop = useAnimatedStyle(() => {
    const p = rimPoint(0.62 + v.orbit.value, W, H, R);
    return { opacity: still ? 0 : v.show.value, transform: [{ translateX: p.x - DOT / 2 }, { translateY: p.y - DOT / 2 }] };
  });
  const ring = useAnimatedStyle(() => ({ opacity: (1 - v.ripple.value) * Math.min(1, v.ripple.value * 6), transform: [{ scale: 0.3 + v.ripple.value * 2.2 }] }));
  const hues = irisOf(true);
  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill} testID="darshan-hold">
      <Animated.View style={[s.basin, { left: INSET, width: W, height: H, bottom: INSET }, frame]}>
        <View style={[StyleSheet.absoluteFill, s.glass]} />
        <View style={[StyleSheet.absoluteFill, s.clip]}>
          <Animated.View style={[s.liquid, { width: W * 2, height: H + 2 * AMP + 2 }, liquid]}>
            <Svg width={W * 2} height={H + 2 * AMP + 2}>
              <Defs>
                <LinearGradient id={`${id}f`} x1="0" y1="0" x2="0" y2="1">
                  <Stop offset="0" stopColor="#F075FF" stopOpacity={0.4} />
                  <Stop offset="0.35" stopColor="#A570F0" stopOpacity={0.36} />
                  <Stop offset="1" stopColor="#96E0FF" stopOpacity={0.34} />
                </LinearGradient>
                <LinearGradient id={`${id}s`} x1="0" y1="0" x2="1" y2="0">
                  {[...hues, ...hues.slice(1)].map((c, i) => (
                    <Stop key={i} offset={i / (hues.length * 2 - 2)} stopColor={c} />
                  ))}
                </LinearGradient>
              </Defs>
              <Path d={wave(true)} fill={`url(#${id}f)`} />
              <Path d={wave(false)} stroke={`url(#${id}s)`} strokeWidth={10} strokeOpacity={0.35} fill="none" />
              <Path d={wave(false)} stroke={`url(#${id}s)`} strokeWidth={2.4} fill="none" />
            </Svg>
          </Animated.View>
        </View>
        <IrisRim width={W} height={H} radius={R} stroke={2.2} />
        <Animated.View style={[s.dot, drop]}>
          <Pearl size={DOT} />
        </Animated.View>
      </Animated.View>
      <Animated.View style={[s.ripple, { left: width / 2 - 60, bottom: INSET + H / 2 - 60 }, ring]} />
    </View>
  );
}

const s = StyleSheet.create({
  basin: { position: "absolute", borderRadius: R },
  glass: { borderRadius: R, backgroundColor: "rgba(5,6,10,0.18)", boxShadow: "inset 0 1px 6px rgba(255,255,255,0.25), 0 8px 24px rgba(0,0,0,0.35)" },
  dot: { position: "absolute", left: 0, top: 0, borderRadius: DOT / 2, boxShadow: "0 0 10px rgba(240,117,255,0.75), 0 0 4px rgba(150,224,255,0.9)" },
  clip: { borderRadius: R, overflow: "hidden" },
  liquid: { position: "absolute", left: 0, top: 0 },
  ripple: { position: "absolute", width: 120, height: 120, borderRadius: 60, borderWidth: 1.5, borderColor: "rgba(240,117,255,0.7)", boxShadow: "0 0 18px rgba(150,224,255,0.5)" },
});
