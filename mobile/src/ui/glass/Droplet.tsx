import { useId } from "react";
import { StyleSheet, View } from "react-native";
import Svg, { Defs, Ellipse, Path, RadialGradient, Rect, Stop } from "react-native-svg";

import { useTheme } from "@/src/theme";
import { IrisRim, svgId } from "@/src/ui/flux/Iris";

type Props = { width: number; height: number; tint?: string };

/**
 * Phase 79 REQ-1240 / 1247: the raised clear droplet lens over a selected segment (owner ref 1). Thick clear glass drawn
 * once as SVG — an almost clear body that thickens at the edge, a bright specular arc on the upper-left rim, a small
 * highlight blob, a coloured glow crescent on the lower rim and the iridescent rim. No live blur. Absolute-fills its parent.
 */
export function Droplet({ width, height, tint }: Props) {
  const { colors, scheme } = useTheme();
  const dark = scheme === "dark";
  const id = svgId(useId());
  const h = height;
  const r = h / 2;
  const w = Math.max(width, h);
  const glow = dark ? "#6FB8FF" : colors.teal;
  return (
    <View pointerEvents="none" style={[StyleSheet.absoluteFill, { borderRadius: r, overflow: "hidden" }]}>
      {tint ? <View style={[StyleSheet.absoluteFill, { backgroundColor: tint, opacity: 0.55 }]} /> : null}
      <Svg width={w} height={h} style={StyleSheet.absoluteFill}>
        <Defs>
          <RadialGradient id={`${id}b`} cx="50%" cy="42%" r="62%">
            <Stop offset="0" stopColor="#FFFFFF" stopOpacity={dark ? 0.02 : 0.6} />
            <Stop offset="0.72" stopColor="#FFFFFF" stopOpacity={dark ? 0.08 : 0.72} />
            <Stop offset="1" stopColor={dark ? "#D8ECFF" : "#FFFFFF"} stopOpacity={dark ? 0.5 : 0.98} />
          </RadialGradient>
          <RadialGradient id={`${id}h`} cx="50%" cy="50%" r="50%">
            <Stop offset="0" stopColor="#FFFFFF" stopOpacity={0.95} />
            <Stop offset="1" stopColor="#FFFFFF" stopOpacity={0} />
          </RadialGradient>
        </Defs>
        <Rect x={0} y={0} width={w} height={h} rx={r} fill={`url(#${id}b)`} />
        <Rect x={h * 0.11} y={h * 0.11} width={w - h * 0.22} height={h * 0.78} rx={r - h * 0.11} stroke={dark ? "#9FD0FF" : "#5F8E9E"} strokeOpacity={dark ? 0.3 : 0.32} strokeWidth={1.2} fill="none" />
        {dark ? null : <Path d={arc(w, h)} transform="translate(0 1.6)" stroke="#2E5662" strokeOpacity={0.22} strokeWidth={Math.max(1.4, h * 0.07)} strokeLinecap="round" fill="none" />}
        <Path d={arc(w, h)} stroke="#FFFFFF" strokeOpacity={1} strokeWidth={Math.max(1.6, h * (dark ? 0.085 : 0.07))} strokeLinecap="round" fill="none" />
        <Rect x={0.75} y={0.75} width={w - 1.5} height={h - 1.5} rx={r - 0.75} stroke="#FFFFFF" strokeOpacity={dark ? 0.4 : 0.9} strokeWidth={1.5} fill="none" />
        <Ellipse cx={Math.min(r * 0.95, w * 0.3)} cy={h * 0.3} rx={Math.min(r * 0.55, w * 0.2)} ry={h * 0.14} fill={`url(#${id}h)`} />
        <Path d={crescent(w, h)} stroke={glow} strokeOpacity={0.28} strokeWidth={h * 0.16} strokeLinecap="round" fill="none" />
        <Path d={crescent(w, h)} stroke={glow} strokeOpacity={dark ? 0.95 : 0.8} strokeWidth={Math.max(1.2, h * 0.055)} strokeLinecap="round" fill="none" />
      </Svg>
      <IrisRim width={w} height={h} radius={r} stroke={1.6} />
      <View style={[s.glint, { left: r * 0.5, top: h * 0.14, width: Math.max(9, h * 0.2), height: Math.max(9, h * 0.2), borderRadius: h * 0.1, opacity: dark ? 0.5 : 0.7 }]} />
    </View>
  );
}

const s = StyleSheet.create({ glint: { position: "absolute", backgroundColor: "#FFFFFF", boxShadow: "0 0 6px 2px rgba(255,255,255,0.6)" } });

/** The specular streak hugging the upper-left rim: from the left side over the top, a third of the way along. */
function arc(w: number, h: number): string {
  const r = h / 2;
  const k = r - h * 0.12;
  const a = Math.PI * 0.84;
  return `M ${r + Math.cos(a) * k} ${r - Math.sin(a) * k} A ${k} ${k} 0 0 1 ${r} ${r - k} L ${Math.max(r, Math.min(w - r, r + w * 0.14))} ${r - k}`;
}

/** The glow crescent on the lower rim (lower-left arc → bottom edge → lower-right arc). */
function crescent(w: number, h: number): string {
  const r = h / 2;
  const k = r - Math.max(1.6, h * 0.08);
  const c = Math.cos(Math.PI / 3.4) * k;
  const d = Math.sin(Math.PI / 3.4) * k;
  return `M ${r - c} ${r + d} A ${k} ${k} 0 0 0 ${r} ${r + k} L ${w - r} ${r + k} A ${k} ${k} 0 0 0 ${w - r + c} ${r + d}`;
}
