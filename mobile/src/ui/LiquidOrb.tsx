import type { LucideIcon } from "@/src/icons";
import { memo, type ReactNode, useEffect, useId } from "react";
import { StyleSheet, View } from "react-native";
import Animated, { Easing, useAnimatedStyle, useReducedMotion, useSharedValue, withTiming } from "react-native-reanimated";
import Svg, { Circle, Defs, Ellipse, LinearGradient, Path, RadialGradient, Stop } from "react-native-svg";

import { type Tone, useTheme } from "@/src/theme";
import { svgId } from "@/src/ui/flux/Iris";
import { toneDeep } from "@/src/ui/orbTone";

type Props = { tone: Tone; level: number; size?: number; icon?: LucideIcon; wave?: boolean; testID?: string };

/**
 * Phase 79 REQ-1243 / 1245 / 1246 (owner refs 2 + 3): a clear glass sphere holding coloured liquid with a wave surface
 * and tiny bubbles, a glow beneath. `level` 0–1 (drawn capped). `wave`: the surface drifts once into place (1.2 s) and
 * stops; reduce-motion = static. F-79b Q-1241: without `wave` (cards, list heads) it is one SVG drawn once — no animated
 * view, no Reanimated hooks — and memoised, so a long list pays for it once per cell.
 */
export const LiquidOrb = memo(function LiquidOrb(p: Props) {
  return p.wave ? <WaveOrb {...p} /> : <Orb {...p} />;
});

function Orb({ tone, level, size: S = 48, icon, testID }: Props) {
  const { scheme } = useTheme();
  const id = svgId(useId());
  return (
    <Ball S={S} tone={tone} dark={scheme === "dark"} icon={icon} testID={testID}>
      <Svg width={S} height={S} style={StyleSheet.absoluteFill}>
        <Liquid S={S} span={S} lv={clamp(level)} tone={tone} id={id} />
        <Glass S={S} id={id} dark={scheme === "dark"} />
      </Svg>
    </Ball>
  );
}

function WaveOrb({ tone, level, size: S = 48, icon, testID }: Props) {
  const { scheme } = useTheme();
  const still = useReducedMotion();
  const shift = useSharedValue(still ? 0 : -S / 2);
  useEffect(() => {
    if (!still) shift.set(withTiming(0, { duration: 1200, easing: Easing.out(Easing.cubic) }));
  }, [still, shift]);
  const drift = useAnimatedStyle(() => ({ transform: [{ translateX: shift.value }] }));
  const id = svgId(useId());
  return (
    <Ball S={S} tone={tone} dark={scheme === "dark"} icon={icon} testID={testID}>
      <Animated.View style={[s.liquid, { width: S * 2 }, drift]}>
        <Svg width={S * 2} height={S}>
          <Liquid S={S} span={S * 2} lv={clamp(level)} tone={tone} id={id} />
        </Svg>
      </Animated.View>
      <Svg width={S} height={S} style={StyleSheet.absoluteFill}>
        <Glass S={S} id={id} dark={scheme === "dark"} />
      </Svg>
    </Ball>
  );
}

/** Drawn level: 0 stays empty; otherwise 10–88 % of the sphere, so a full (or capped) value still shows its wave top (F-79c). */
const clamp = (v: number) => (v <= 0 ? 0 : 0.1 + 0.78 * Math.min(1, v));

/** The sphere: glow beneath, a faint glass fill, its contents clipped round, the icon on top. */
function Ball({ S, tone, dark, icon: Icon, testID, children }: { S: number; tone: Tone; dark: boolean; icon?: LucideIcon; testID?: string; children: ReactNode }) {
  return (
    <View testID={testID} style={{ width: S, height: S, borderRadius: S / 2, boxShadow: `0 ${S * 0.12}px ${S * 0.32}px ${toneDeep[tone][0]}${dark ? "88" : "55"}` }} importantForAccessibility="no-hide-descendants" accessibilityElementsHidden>
      <View style={[s.ball, { borderRadius: S / 2, backgroundColor: dark ? "rgba(255,255,255,0.06)" : "rgba(255,255,255,0.55)" }]}>
        {children}
        {Icon ? (
          <View style={[s.icon, { top: S * 0.18 }]}>
            <Icon size={Math.round(S * 0.42)} color="#FFFFFF" strokeWidth={2} />
          </View>
        ) : null}
      </View>
    </View>
  );
}

/** The liquid (SVG parts): a wave of period S across `span`, a lighter surface line and three bubbles. */
function Liquid({ S, span, lv, tone, id }: { S: number; span: number; lv: number; tone: Tone; id: string }) {
  const [top, deep] = toneDeep[tone];
  const y = S * (1 - lv);
  const a = S * 0.045 * Math.min(1, lv * 4, (1 - lv) * 4 + 0.15);
  const q = S / 4;
  const wave = `M 0 ${y} Q ${q} ${y - a} ${2 * q} ${y}` + Array.from({ length: Math.round(span / (2 * q)) - 1 }, (_, i) => ` T ${(i + 2) * 2 * q} ${y}`).join("");
  if (lv <= 0) return null;
  return (
    <>
      <Defs>
        <LinearGradient id={`${id}l`} x1="0" y1="0" x2="0" y2="1">
          <Stop offset={String(1 - lv)} stopColor={top} />
          <Stop offset="1" stopColor={deep} />
        </LinearGradient>
      </Defs>
      <Path d={`${wave} L ${span} ${S} L 0 ${S} Z`} fill={`url(#${id}l)`} />
      <Path d={wave} stroke={top} strokeOpacity={1} strokeWidth={Math.max(2, S * 0.09)} fill="none" />
      <Path d={wave} stroke="#FFFFFF" strokeOpacity={0.7} strokeWidth={Math.max(1, S * 0.03)} fill="none" />
      {lv > 0.15 ? [0.34, 0.45, 0.56, 0.64, 0.7].map((x, i) => <Circle key={x} cx={S * (x + (span > S ? 0.5 : 0))} cy={y + (S - y) * (0.25 + (i % 3) * 0.25)} r={S * (0.016 + (i % 3) * 0.006)} fill="#FFFFFF" fillOpacity={0.65} />) : null}
    </>
  );
}

/** The sphere's glass over the liquid (SVG parts): edge thickening, a top-left highlight, a bright rim. */
function Glass({ S, id, dark }: { S: number; id: string; dark: boolean }) {
  return (
    <>
      <Defs>
        <RadialGradient id={`${id}g`} cx="45%" cy="40%" r="58%">
          <Stop offset="0.6" stopColor="#FFFFFF" stopOpacity={0} />
          <Stop offset="1" stopColor="#FFFFFF" stopOpacity={dark ? 0.35 : 0.6} />
        </RadialGradient>
      </Defs>
      <Circle cx={S / 2} cy={S / 2} r={S / 2} fill={`url(#${id}g)`} />
      <Ellipse cx={S * 0.34} cy={S * 0.24} rx={S * 0.15} ry={S * 0.08} fill="#FFFFFF" fillOpacity={0.85} transform={`rotate(-30 ${S * 0.34} ${S * 0.24})`} />
      <Circle cx={S / 2} cy={S / 2} r={S / 2 - 0.75} stroke="#FFFFFF" strokeOpacity={dark ? 0.55 : 0.9} strokeWidth={1.5} fill="none" />
    </>
  );
}

const s = StyleSheet.create({
  ball: { position: "absolute", top: 0, left: 0, right: 0, bottom: 0, overflow: "hidden" },
  liquid: { position: "absolute", top: 0, bottom: 0, left: 0 },
  icon: { position: "absolute", left: 0, right: 0, bottom: 0, alignItems: "center", justifyContent: "center" },
});
