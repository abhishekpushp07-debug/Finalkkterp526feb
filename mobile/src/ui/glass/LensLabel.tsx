import { Platform, StyleSheet, Text, View } from "react-native";

import { font } from "@/src/theme";
import { Txt } from "@/src/ui/Txt";

/**
 * F-81b: a lens segment's word — chosen = Bold 700, others = Medium 500 (light and dark). `reserve` (sliding rows,
 * content-sized chips): the box is always as wide as the bold word, so choosing never moves a chip. Web: the bold width
 * from a canvas measure (no second copy of the word in the page); native: a hidden bold copy sizes the box.
 */
const WEB = Platform.OS === "web";
const SIZE = 12.5; // Txt "caption"
const widths = new Map<string, number>();
let ctx: CanvasRenderingContext2D | null | undefined;

function boldWidth(text: string): number {
  if (widths.has(text)) return widths.get(text) as number;
  if (ctx === undefined) ctx = typeof document === "undefined" ? null : document.createElement("canvas").getContext("2d");
  if (!ctx) return 0;
  ctx.font = `700 ${SIZE}px ${font("Bold")}`;
  const w = Math.ceil(ctx.measureText(text).width) + 3; // + slack: the page draws a bold word up to ~1 px wider than the canvas measure
  widths.set(text, w);
  return w;
}

export function LensLabel({ text, on, color, reserve }: { text: string; on: boolean; color: string; reserve?: boolean }) {
  const look = on ? s.on : s.off;
  if (!reserve) return <Txt v="caption" color={color} style={look} lines={1}>{text}</Txt>;
  if (WEB) return <Txt v="caption" color={color} style={[look, s.center, { minWidth: boldWidth(text) }]}>{text}</Txt>;
  return (
    <View>
      <Txt v="caption" color={color} style={[look, s.center]}>{text}</Txt>
      <Text style={s.ghost} accessibilityElementsHidden importantForAccessibility="no-hide-descendants">{text}</Text>
    </View>
  );
}

// web: the weight is also said as a number (what the page reports), with no synthesized bold on top of the Bold face
const s = StyleSheet.create({
  on: { fontFamily: font("Bold"), ...(WEB ? ({ fontWeight: "700", fontSynthesis: "none" } as object) : null) },
  off: { fontFamily: font("Medium"), ...(WEB ? ({ fontWeight: "500", fontSynthesis: "none" } as object) : null) },
  center: { textAlign: "center" },
  ghost: { fontFamily: font("Bold"), fontSize: SIZE, lineHeight: 17, height: 0, opacity: 0 },
});
