import { LinearGradient } from "expo-linear-gradient";
import type { LucideIcon } from "@/src/icons";
import { StyleSheet, View } from "react-native";

import { space, type Tone } from "@/src/theme";
import { pillDeep } from "@/src/ui/orbTone";
import { Txt } from "@/src/ui/Txt";

type Props = { text: string; tone: Tone; Icon?: LucideIcon; testID?: string; small?: boolean };

/**
 * Phase 79 REQ-1242: a glossy accent pill in its meaning colour (owner ref 1, the red "★ Important"): a deep fill that
 * lightens toward the top, a glass gloss over the upper half, a bright top rim and a soft glow of its own colour.
 * The words are white on the deep fill (≥ 4.5:1 in both themes). Pre-rendered gradients only.
 */
export function GlossPill({ text, tone, Icon, testID, small }: Props) {
  const [top, deep] = pillDeep[tone];
  const h = small ? 22 : 30;
  return (
    <View testID={testID} style={[s.pill, { height: h, borderRadius: h / 2, paddingHorizontal: small ? space.sm : space.md, boxShadow: `0 3px 10px ${top}66` }]}>
      <LinearGradient colors={[top, deep]} start={{ x: 0.5, y: 0 }} end={{ x: 0.5, y: 1 }} style={[StyleSheet.absoluteFill, { borderRadius: h / 2 }]} />
      <LinearGradient colors={["rgba(255,255,255,0.34)", "rgba(255,255,255,0.04)"]} style={[s.gloss, { height: h * 0.48, borderRadius: h / 2 }]} />
      <View pointerEvents="none" style={[StyleSheet.absoluteFill, s.rim, { borderRadius: h / 2 }]} />
      {Icon ? (
        <View>
          <Icon size={small ? 11 : 14} color="#FFFFFF" fill="#FFFFFF" />
        </View>
      ) : null}
      <Txt v={small ? "caption" : "label"} color="#FFFFFF" lines={1}>
        {text}
      </Txt>
    </View>
  );
}

const s = StyleSheet.create({
  pill: { flexDirection: "row", alignItems: "center", alignSelf: "flex-start", gap: 6, overflow: "hidden" },
  gloss: { position: "absolute", top: 1, left: 4, right: 4 },
  rim: { borderWidth: 1, borderTopColor: "rgba(255,255,255,0.6)", borderLeftColor: "rgba(255,255,255,0.25)", borderRightColor: "rgba(255,255,255,0.25)", borderBottomColor: "rgba(0,0,0,0.2)" },
});
