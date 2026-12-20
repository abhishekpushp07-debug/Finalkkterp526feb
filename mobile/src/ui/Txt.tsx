import { type ComponentRef, type ReactNode, useLayoutEffect, useRef, useState } from "react";
import { Platform, type StyleProp, StyleSheet, Text, type TextStyle } from "react-native";

import { font, useTheme } from "@/src/theme";

/**
 * Phase 58 D-55: one type scale. Display 28/34 · Title 20/26 · Heading 16/22 semibold · Body 15/21 · Caption 12.5/17 ·
 * Micro 11/14; letter-spacing −0.2 on Display / Title. The older names map onto it (card = Heading, label = Body medium,
 * small / caption = Caption, number = Display) so no screen changes words or order.
 */
const VARIANTS = {
  display: { fontSize: 28, lineHeight: 34, fontFamily: font("Bold"), letterSpacing: -0.2 },
  title: { fontSize: 20, lineHeight: 26, fontFamily: font("Bold"), letterSpacing: -0.2 },
  card: { fontSize: 16, lineHeight: 22, fontFamily: font("SemiBold") },
  body: { fontSize: 15, lineHeight: 21, fontFamily: font("Regular") },
  label: { fontSize: 15, lineHeight: 21, fontFamily: font("Medium") },
  small: { fontSize: 12.5, lineHeight: 17, fontFamily: font("Regular") },
  caption: { fontSize: 12.5, lineHeight: 17, fontFamily: font("Medium") },
  micro: { fontSize: 11, lineHeight: 14, fontFamily: font("Bold"), letterSpacing: 0.6, textTransform: "uppercase" },
  caps: { fontSize: 12, lineHeight: 16, fontFamily: font("SemiBold"), letterSpacing: 0.8, textTransform: "uppercase" },
  number: { fontSize: 28, lineHeight: 34, fontFamily: font("Bold"), letterSpacing: -0.2 },
} satisfies Record<string, TextStyle>;

type Props = {
  v?: keyof typeof VARIANTS;
  color?: string;
  muted?: boolean;
  lines?: number;
  /** One line that shrinks to fit (money in tiles at large font sizes never breaks mid-number). */
  fit?: boolean;
  style?: StyleProp<TextStyle>;
  testID?: string;
  children: ReactNode;
};

/** F-23-1: react-native-web ignores adjustsFontSizeToFit, so a long tile figure showed "₹1,37,44,957...." at 360
 * wide. On web the font shrinks (Phase 65: down to the same 0.45 floor, REQ-967) until the whole figure fits; phones keep the native fit. */
function useWebFit(on: boolean, style: StyleProp<TextStyle>, text: ReactNode) {
  const ref = useRef<ComponentRef<typeof Text>>(null);
  const [scale, setScale] = useState(1);
  const size = on ? StyleSheet.flatten(style)?.fontSize : undefined; // F-79b: only a fitting text measures · Phase 70: a new start size (a tile row's shared size) measures again
  const [seen, setSeen] = useState([text, size]);
  if (seen[0] !== text || seen[1] !== size) {
    setSeen([text, size]);
    setScale(1);
  }
  useLayoutEffect(() => {
    const el = ref.current as unknown as HTMLElement | null;
    const check = () => el?.clientWidth && el.scrollWidth > el.clientWidth && scale > 0.45 && setScale(Math.max(0.45, ((scale * el.clientWidth) / el.scrollWidth) * 0.96));
    if (!on || !el) return;
    check();
    const later = requestAnimationFrame(check); // Phase 75 REQ-1163: a size that changes after drawing (large text, a late font) is measured again
    return () => cancelAnimationFrame(later);
  }, [on, scale, text, size]);
  return { ref, shrink: on && scale < 1 && size ? { fontSize: size * scale } : null };
}

/** D-56: "₹" (and a leading minus) in the regular weight; the figure keeps its own weight. The text stays the same string. */
const RUPEE = /^([−-]?)₹(.+)$/;
const RUPEE_LOOK = { fontFamily: font("Regular") };

export function Txt({ v = "body", color, muted, lines, fit, style, testID, children }: Props) {
  const { colors } = useTheme();
  const look = [VARIANTS[v], { color: color ?? (muted ? colors.muted : colors.onSurface), fontVariant: ["tabular-nums"] as TextStyle["fontVariant"] }, style];
  const { ref, shrink } = useWebFit(!!fit && Platform.OS === "web", look, children);
  return (
    <Text
      ref={ref}
      testID={testID}
      numberOfLines={fit ? 1 : lines}
      adjustsFontSizeToFit={fit}
      minimumFontScale={fit ? 0.45 : undefined}
      style={[look, shrink]}
    >
      {typeof children === "string" && RUPEE.test(children) ? (
        <>
          {children.replace(RUPEE, "$1")}
          <Text style={RUPEE_LOOK}>₹</Text>
          {children.replace(RUPEE, "$2")}
        </>
      ) : (
        children
      )}
    </Text>
  );
}
