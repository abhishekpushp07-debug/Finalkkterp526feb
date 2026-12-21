import { useEffect, useId, useState } from "react";
import { Platform, StyleSheet, View } from "react-native";
import Animated, { type SharedValue, useAnimatedProps, useAnimatedReaction, useAnimatedStyle, useReducedMotion, useSharedValue, withSpring } from "react-native-reanimated";
import { scheduleOnRN } from "react-native-worklets";
import Svg, { Defs, LinearGradient, Path, Stop } from "react-native-svg";

import { useTheme } from "@/src/theme";
import { Splash } from "@/src/delight/Splash";
import { IrisRim, irisOf, svgId } from "@/src/ui/flux/Iris";
import { Pearl } from "@/src/ui/flux/Pearl";

const APath = Animated.createAnimatedComponent(Path);
/** One overshoot on release (damping ratio ≈ 0.5). */
const SNAP = { damping: 15, stiffness: 240 } as const;
const DROP = 22;
const SAG_MAX = 34;
const DEMOS = new Set<(px: number) => void>();

/**
 * Pocket 8: the elastic string under the header (Elastic Slider look). `pull` = px pulled; it bends live while the pull grows
 * and snaps back with one overshoot when it falls; Phase 81 REQ-1282: the droplet stretches with the pull, splashes on release. Draw only — the refresh trigger and request stay the RefreshControl's.
 */
export function ElasticString({ pull, top }: { pull: SharedValue<number>; top: number }) {
  const { scheme } = useTheme();
  const still = useReducedMotion();
  const id = svgId(useId());
  const [w, setW] = useState(0);
  const sag = useSharedValue(0);
  // Evidence on the web preview only: the web has no pull gesture, so a dev hook can set a pull to photograph it.
  const demo = useSharedValue(0);
  useEffect(() => {
    if (!__DEV__) return;
    const set = (px: number) => demo.set(still ? px : withSpring(px, SNAP));
    DEMOS.add(set);
    (globalThis as { __fluxPull?: (px: number) => void }).__fluxPull = (px: number) => DEMOS.forEach((f) => f(px));
    return () => void DEMOS.delete(set);
  }, [demo, still]);
  useAnimatedReaction(
    () => Math.min(SAG_MAX, Math.max(pull.value, demo.value) * 0.4),
    (to, was) => {
      // Growing = follow the finger; falling = snap back with the spring (no overshoot with reduce-motion).
      if (still || was === null || to >= was) sag.set(to);
      else if (to === 0) sag.set(withSpring(0, SNAP));
      else sag.set(to);
    },
  );
  const [a, b] = [22, w - 22];
  const mid = w / 2;
  // Native: the path bends on the UI thread. Web (no animated SVG paths there): the same path from a JS copy of the sag.
  const [webSag, setWebSag] = useState(0);
  const WEB = Platform.OS === "web";
  useAnimatedReaction(
    () => sag.value,
    (v) => {
      if (WEB) scheduleOnRN(setWebSag, v);
    },
  );
  const bend = (v: number) => `M ${a} 6 Q ${mid} ${6 + v * 2} ${b} 6`;
  const line = useAnimatedProps(() => ({ d: `M ${a} 6 Q ${mid} ${6 + sag.value * 2} ${b} 6` }));
  const pathProps = WEB ? { d: bend(webSag) } : { animatedProps: line };
  const drop = useAnimatedStyle(() => ({ opacity: Math.min(1, Math.abs(sag.value) / 6), transform: [{ translateY: sag.value - DROP + 7 }, { scaleY: 1 + sag.value / 60 }, { scaleX: 1 - sag.value / 180 }] }));
  const shown = useAnimatedStyle(() => ({ opacity: Math.min(1, Math.abs(sag.value) / 4) }));
  const hues = irisOf(scheme === "dark");
  return (
    <View pointerEvents="none" style={[s.wrap, { top }]} onLayout={(e) => setW(e.nativeEvent.layout.width)} testID="elastic-string">
      {w > 0 ? (
        <Animated.View style={[StyleSheet.absoluteFill, shown]}>
          <Svg width={w} height={SAG_MAX * 2 + 16}>
            <Defs>
              <LinearGradient id={id} x1="0" y1="0" x2="1" y2="0">
                {hues.map((c, i) => (
                  <Stop key={i} offset={i / (hues.length - 1)} stopColor={c} />
                ))}
              </LinearGradient>
            </Defs>
            <APath {...pathProps} stroke={`url(#${id})`} strokeWidth={8} strokeOpacity={0.3} fill="none" strokeLinecap="round" />
            <APath {...pathProps} stroke={`url(#${id})`} strokeWidth={2} fill="none" strokeLinecap="round" />
          </Svg>
          {[a, b].map((x, i) => (
            <View key={i} style={[s.anchor, { left: x - 4 }]}>
              <Pearl size={8} />
            </View>
          ))}
          <Animated.View style={[s.drop, { left: mid - DROP / 2 }, drop]}>
            <View style={[s.glass, scheme === "dark" ? s.glassDark : s.glassLight]} />
            <IrisRim width={DROP} height={DROP} radius={DROP / 2} stroke={1.4} />
            <View style={s.spec} />
          </Animated.View>
          <Splash sag={sag} x={mid} still={still} />
        </Animated.View>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { position: "absolute", left: 0, right: 0, height: SAG_MAX * 2 + 16, zIndex: 5 },
  anchor: { position: "absolute", top: 2 },
  spec: { position: "absolute", left: 5, top: 4, width: 5, height: 5, borderRadius: 3, backgroundColor: "#FFFFFF" },
  drop: { position: "absolute", top: 0, width: DROP, height: DROP, borderRadius: DROP / 2 },
  glass: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0, borderRadius: DROP / 2 },
  glassDark: { backgroundColor: "rgba(255,255,255,0.08)", boxShadow: "inset 0 2px 4px rgba(255,255,255,0.35), 0 4px 10px rgba(0,0,0,0.5)" },
  glassLight: { backgroundColor: "rgba(255,255,255,0.55)", boxShadow: "inset 0 2px 4px rgba(255,255,255,0.9), 0 4px 10px rgba(15,39,51,0.18)" },
});
