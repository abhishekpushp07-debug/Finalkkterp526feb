import { useId } from "react";
import { LinearGradient as Fade } from "expo-linear-gradient";
import { StyleSheet, View } from "react-native";
import Animated, { type SharedValue, useAnimatedStyle } from "react-native-reanimated";
import Svg, { Defs, LinearGradient, Rect, Stop } from "react-native-svg";

import { useTheme } from "@/src/theme";

/** D-26 signature: warm amber ends → cyan → violet → pink → amber. Light ground gets the same hues, deeper. */
const IRIS = {
  dark: ["#FFC98A", "#96E0FF", "#A570F0", "#F075FF", "#FFC98A"],
  light: ["#E2A75E", "#3FB3E6", "#8F5CE6", "#E05FEA", "#E2A75E"],
} as const;
const AT = [0, 0.24, 0.5, 0.76, 1];

export const irisOf = (dark: boolean) => (dark ? IRIS.dark : IRIS.light);
export const svgId = (raw: string) => `i${raw.replace(/[^a-zA-Z0-9]/g, "")}`;

type Props = {
  width: number;
  height: number;
  radius: number;
  /** Stroke width (hair-thin by default). */
  stroke?: number;
  /** Very faint version for panes (D-26). */
  soft?: boolean;
  /** Hot spot: x (px, from the left) where the rim glows brightest — e.g. the knob's centre. */
  hot?: SharedValue<number>;
  hotWidth?: number;
};

function RimSvg({ width, height, radius, stroke, id, alpha, light, edge }: { width: number; height: number; radius: number; stroke: number; id: string; alpha: number; light: number; edge?: boolean }) {
  const { scheme } = useTheme();
  const hues = irisOf(scheme === "dark");
  const inset = stroke / 2;
  const box = { x: inset, y: inset, width: Math.max(0, width - stroke), height: Math.max(0, height - stroke), rx: Math.max(0, radius - inset) };
  return (
    <Svg width={width} height={height} style={StyleSheet.absoluteFill}>
      <Defs>
        <LinearGradient id={`${id}c`} x1="0" y1="0.35" x2="1" y2="0.65">
          {hues.map((c, i) => (
            <Stop key={i} offset={AT[i]} stopColor={c} stopOpacity={alpha} />
          ))}
        </LinearGradient>
        {/* Light from the top-left: a white sheen over the upper-left run of the rim. */}
        {/* Light ground: a thin dark under-edge gives the rim definition on pale silk. */}
        <LinearGradient id={`${id}d`} x1="0" y1="0" x2="0" y2="1">
          <Stop offset="0.55" stopColor="#0F2733" stopOpacity={0} />
          <Stop offset="1" stopColor="#0F2733" stopOpacity={0.28} />
        </LinearGradient>
        <LinearGradient id={`${id}l`} x1="0" y1="0" x2="0.7" y2="1">
          <Stop offset="0" stopColor="#FFFFFF" stopOpacity={light} />
          <Stop offset="0.45" stopColor="#FFFFFF" stopOpacity={0} />
        </LinearGradient>
      </Defs>
      <Rect {...box} stroke={`url(#${id}c)`} strokeWidth={stroke} fill="none" />
      <Rect {...box} stroke={`url(#${id}l)`} strokeWidth={stroke} fill="none" />
      {edge ? <Rect x={stroke} y={stroke} width={Math.max(0, width - stroke * 2)} height={Math.max(0, height - stroke * 2)} rx={Math.max(0, radius - stroke)} stroke={`url(#${id}d)`} strokeWidth={0.8} fill="none" /> : null}
    </Svg>
  );
}

/** A window over a brighter copy of the rim that travels with `hot`; two nested windows soften its ends. */
function Hot({ width, height, radius, stroke, hot, span, id }: { width: number; height: number; radius: number; stroke: number; hot: SharedValue<number>; span: number; id: string }) {
  const outer = useAnimatedStyle(() => ({ transform: [{ translateX: hot.value - span / 2 }] }));
  const inner = useAnimatedStyle(() => ({ transform: [{ translateX: -(hot.value - span / 2) }] }));
  return (
    <Animated.View pointerEvents="none" style={[s.window, { width: span, height }, outer]}>
      <Animated.View style={[{ width, height }, inner]}>
        <RimSvg width={width} height={height} radius={radius} stroke={stroke * 1.5} id={id} alpha={1} light={1} />
      </Animated.View>
    </Animated.View>
  );
}

/** Pocket 1: the iridescent rim (absolute-fills its parent; give the size and corner radius). */
export function IrisRim({ width, height, radius, stroke = 1.2, soft, hot, hotWidth = 40 }: Props) {
  const { scheme } = useTheme();
  const id = svgId(useId());
  const dark = scheme === "dark";
  if (width <= 0 || height <= 0) return null;
  const alpha = (dark ? 0.95 : 0.92) * (soft ? 0.3 : 1);
  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill}>
      <RimSvg width={width} height={height} radius={radius} stroke={stroke} id={id} alpha={alpha} light={soft ? 0.3 : dark ? 0.75 : 0.95} edge={!dark && !soft} />
      {hot && !soft ? (
        <>
          <View style={[StyleSheet.absoluteFill, s.half]}>
            <Hot width={width} height={height} radius={radius} stroke={stroke} hot={hot} span={hotWidth * 1.8} id={`${id}h`} />
          </View>
          <Hot width={width} height={height} radius={radius} stroke={stroke} hot={hot} span={hotWidth} id={`${id}k`} />
        </>
      ) : null}
    </View>
  );
}

/** Pocket 12: the hairline iridescent top edge of a sheet. */
export function IrisEdge() {
  const { scheme } = useTheme();
  return <Fade pointerEvents="none" colors={[...irisOf(scheme === "dark")]} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={s.edge} />;
}

const s = StyleSheet.create({
  edge: { position: "absolute", top: 0, left: 28, right: 28, height: 1.5, borderRadius: 1, opacity: 0.9 },
  window: { position: "absolute", left: 0, top: 0, overflow: "hidden" },
  half: { opacity: 0.45 },
});
