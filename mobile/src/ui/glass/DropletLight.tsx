import { useId } from "react";
import { StyleSheet, View } from "react-native";
import Svg, { Defs, Ellipse, LinearGradient, Path, Rect, Stop } from "react-native-svg";

import { svgId } from "@/src/ui/flux/Iris";

type Props = { width: number; height: number; tint?: string };

/**
 * Phase 80 REQ-1260: the Light lens as a raised clear droplet on pale silk (ref 1 in Light) — a clear centre that lets the
 * track show through, milky thick edges, a crisp white rim brightest on the top edge, a white gloss cap, an inner
 * refraction ring that deepens toward the bottom and a teal caustic on the lower rim. Drawn once as SVG (no blur);
 * the soft drop shadow beneath is the lens view's own shadow.
 */
export function DropletLight({ width, height, tint }: Props) {
  const id = svgId(useId());
  const h = height;
  const r = h / 2;
  const w = Math.max(width, h);
  const i = h * 0.13;
  return (
    <View pointerEvents="none" style={[StyleSheet.absoluteFill, { borderRadius: r, overflow: "hidden" }]}>
      {tint ? <View style={[StyleSheet.absoluteFill, { backgroundColor: tint, opacity: 0.4 }]} /> : null}
      <Svg width={w} height={h} style={StyleSheet.absoluteFill}>
        <Defs>
          <LinearGradient id={`${id}b`} x1="0" y1="0" x2="0" y2="1">
            <Stop offset="0" stopColor="#FFFFFF" stopOpacity={0.62} />
            <Stop offset="0.5" stopColor="#FFFFFF" stopOpacity={0.22} />
            <Stop offset="1" stopColor="#DDF1F3" stopOpacity={0.7} />
          </LinearGradient>
          <LinearGradient id={`${id}r`} x1="0" y1="0" x2="0" y2="1">
            <Stop offset="0" stopColor="#FFFFFF" stopOpacity={1} />
            <Stop offset="1" stopColor="#7FA9B6" stopOpacity={0.7} />
          </LinearGradient>
          <LinearGradient id={`${id}i`} x1="0" y1="0" x2="0" y2="1">
            <Stop offset="0.3" stopColor="#3F6F7E" stopOpacity={0} />
            <Stop offset="1" stopColor="#3F6F7E" stopOpacity={0.45} />
          </LinearGradient>
          <LinearGradient id={`${id}g`} x1="0" y1="0" x2="0" y2="1">
            <Stop offset="0" stopColor="#FFFFFF" stopOpacity={0.95} />
            <Stop offset="1" stopColor="#FFFFFF" stopOpacity={0} />
          </LinearGradient>
        </Defs>
        <Rect x={0} y={0} width={w} height={h} rx={r} fill={`url(#${id}b)`} />
        <Rect x={i} y={i} width={w - 2 * i} height={h - 2 * i} rx={r - i} stroke={`url(#${id}i)`} strokeWidth={1.4} fill="none" />
        <Rect x={h * 0.2} y={h * 0.07} width={w - h * 0.4} height={h * 0.34} rx={h * 0.17} fill={`url(#${id}g)`} />
        <Path d={crescent(w, h)} stroke="#8FE6DA" strokeOpacity={0.35} strokeWidth={h * 0.14} strokeLinecap="round" fill="none" />
        <Path d={crescent(w, h)} stroke="#2FB8A8" strokeOpacity={0.85} strokeWidth={Math.max(1.2, h * 0.045)} strokeLinecap="round" fill="none" />
        <Ellipse cx={Math.min(r * 0.95, w * 0.3)} cy={h * 0.24} rx={Math.min(r * 0.62, w * 0.22)} ry={h * 0.085} fill="#FFFFFF" fillOpacity={0.95} />
        <Rect x={1.75} y={1.75} width={w - 3.5} height={h - 3.5} rx={r - 1.75} stroke={`url(#${id}r)`} strokeWidth={2.5} fill="none" />
        <Rect x={0.5} y={0.5} width={w - 1} height={h - 1} rx={r - 0.5} stroke="#4F7887" strokeOpacity={0.55} strokeWidth={1} fill="none" />
      </Svg>
    </View>
  );
}

/** The glow crescent on the lower rim (lower-left arc → bottom edge → lower-right arc); the Dark droplet uses it too. */
export function crescent(w: number, h: number): string {
  const r = h / 2;
  const k = r - Math.max(1.6, h * 0.08);
  const c = Math.cos(Math.PI / 3.4) * k;
  const d = Math.sin(Math.PI / 3.4) * k;
  return `M ${r - c} ${r + d} A ${k} ${k} 0 0 0 ${r} ${r + k} L ${w - r} ${r + k} A ${k} ${k} 0 0 0 ${w - r + c} ${r + d}`;
}
