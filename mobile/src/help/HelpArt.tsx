import { StyleSheet, View } from "react-native";
import Svg, { Circle, Rect } from "react-native-svg";

import type { HelpCard } from "@/src/help/cards";
import { useTheme } from "@/src/theme";
import { ToneBubble } from "@/src/ui/ToneBubble";

const W = 76;
const H = 96;
const BUBBLE: Record<HelpCard["spot"], { left: number; top: number }> = {
  top: { left: 40, top: 4 },
  card: { left: 22, top: 30 },
  edge: { left: 42, top: 30 },
  bottom: { left: 22, top: 58 },
  full: { left: 20, top: 26 },
};

/**
 * Phase 85: a tiny drawing of our own screen — a frosted phone with a chip row, two cards and the tab bar — and the
 * feature's icon bubble where it lives. Drawn from the theme (Light and Dark), a few SVG shapes, no picture file.
 */
export function HelpArt({ card }: { card: HelpCard }) {
  const { colors, tone } = useTheme();
  const ink = tone[card.tone];
  const at = BUBBLE[card.spot];
  return (
    <View testID={`help-art-${card.key}`} style={s.box} importantForAccessibility="no-hide-descendants" accessibilityElementsHidden>
      <Svg width={W} height={H}>
        <Rect x={1} y={1} width={W - 2} height={H - 2} rx={14} fill={colors.surfaceSecondary} stroke={colors.glassEdge} />
        <Rect x={10} y={10} width={22} height={7} rx={3.5} fill={ink} fillOpacity={card.spot === "top" ? 0.55 : 0.18} />
        <Rect x={36} y={10} width={16} height={7} rx={3.5} fill={colors.onSurface} fillOpacity={0.12} />
        <Rect x={10} y={24} width={56} height={24} rx={7} fill={colors.bubble} stroke={card.spot === "card" || card.spot === "edge" ? ink : colors.rim} strokeOpacity={0.7} />
        <Rect x={16} y={30} width={26} height={4} rx={2} fill={colors.onSurface} fillOpacity={0.25} />
        <Rect x={16} y={38} width={34} height={5} rx={2.5} fill={colors.onSurface} fillOpacity={0.45} />
        <Rect x={10} y={54} width={56} height={18} rx={6} fill={colors.bubble} stroke={colors.rim} />
        <Rect x={6} y={78} width={64} height={12} rx={6} fill={colors.onSurface} fillOpacity={card.spot === "bottom" ? 0.16 : 0.07} />
        {[18, 32, 46, 60].map((x) => <Circle key={x} cx={x} cy={84} r={2.4} fill={card.spot === "bottom" && x === 60 ? ink : colors.onSurface} fillOpacity={0.4} />)}
      </Svg>
      <View style={[s.bubble, at]}>
        <ToneBubble icon={card.icon} tone={card.tone} size={34} />
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  box: { width: W, height: H },
  bubble: { position: "absolute" },
});
