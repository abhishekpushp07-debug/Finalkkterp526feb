import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import { Platform, StyleSheet, View } from "react-native";
import Svg, { Defs, Ellipse, Path, RadialGradient, Stop } from "react-native-svg";

import { useTheme } from "@/src/theme";
import { IrisRim } from "@/src/ui/flux/Iris";
import { useSilk } from "@/src/ui/glass/Silk";

/** Android 9–11 draws the lens without the refraction copy (same shape and specular). */
export const REFRACT = Platform.OS !== "android" || Number(Platform.Version) >= 31;

/** `iris`: Phase 28 Lens v2 — the iridescent rim around the lens (D-26). */
type Props = { width: number; height: number; selected?: boolean; tint?: string; refract?: boolean; clear?: boolean; iris?: boolean };

/**
 * M-2 lens: convex glass. Absolute-fills its parent (give the parent the size, radius and overflow hidden).
 * Fill, a magnified copy of the silk behind (scaled 1.15, offset — the refraction look, no shader), a soft highlight
 * blob top-left, a bright crescent specular on the lower rim, a faint chromatic edge and a rose hint when selected.
 */
export function Lens({ width, height, selected, tint, refract = true, clear, iris }: Props) {
  const { colors } = useTheme();
  const { image, faint } = useSilk();
  const r = height / 2;
  const w = Math.max(width, height);
  return (
    <View pointerEvents="none" style={[StyleSheet.absoluteFill, { borderRadius: r, overflow: "hidden" }]}>
      {refract && REFRACT ? <Image source={image} contentFit="cover" style={[s.copy, { opacity: 0.55 * faint, width: w * 1.15, height: height * 1.6, left: -w * 0.075, top: -height * 0.35 }]} /> : null}
      {clear ? null : <LinearGradient colors={[colors.lensFillA, colors.lensFillB]} start={{ x: 0.2, y: 0 }} end={{ x: 0.8, y: 1 }} style={StyleSheet.absoluteFill} />}
      {tint ? <View style={[StyleSheet.absoluteFill, { backgroundColor: tint }]} /> : null}
      <Svg width={w} height={height} style={StyleSheet.absoluteFill}>
        <Defs>
          <RadialGradient id="blob" cx="50%" cy="50%" r="50%">
            <Stop offset="0" stopColor={colors.lensSpec} stopOpacity={0.9} />
            <Stop offset="1" stopColor={colors.lensSpec} stopOpacity={0} />
          </RadialGradient>
        </Defs>
        <Ellipse cx={Math.min(r * 0.85, w * 0.3)} cy={height * 0.3} rx={Math.min(r * 0.55, w * 0.2)} ry={height * 0.16} fill="url(#blob)" />
        {/* crescent specular hugging the lower rim (lower-left arc → bottom edge → lower-right arc) */}
        <Path d={crescent(w, height)} stroke={colors.lensSpec} strokeOpacity={iris ? 1 : 0.8} strokeWidth={Math.max(1, height * (iris ? 0.05 : 0.035))} strokeLinecap="round" fill="none" />
      </Svg>
      <View style={[StyleSheet.absoluteFill, s.edge, { borderRadius: r, borderTopColor: colors.glassRimHi, borderLeftColor: colors.glassRimHi, borderRightColor: colors.lensEdgeB, borderBottomColor: selected ? colors.lensEdgeA : colors.glassRimLo }]} />
      {iris ? <IrisRim width={w} height={height} radius={r} stroke={1.8} /> : null}
    </View>
  );
}

function crescent(w: number, h: number): string {
  const r = h / 2;
  const i = Math.max(1.2, h * 0.06);
  const k = r - i;
  const c = Math.cos(Math.PI / 3.2) * k;
  const d = Math.sin(Math.PI / 3.2) * k;
  return `M ${r - c} ${r + d} A ${k} ${k} 0 0 0 ${r} ${h - i} L ${w - r} ${h - i} A ${k} ${k} 0 0 0 ${w - r + c} ${r + d}`;
}

const s = StyleSheet.create({
  copy: { position: "absolute", opacity: 0.55 },
  edge: { borderWidth: 1 },
});
