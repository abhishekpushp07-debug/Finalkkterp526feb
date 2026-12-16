import { type ComponentRef, type ReactNode, useLayoutEffect, useRef, useState } from "react";
import { Platform, type StyleProp, StyleSheet, Text, type TextStyle } from "react-native";

import { font, useTheme } from "@/src/theme";

const VARIANTS = {
  display: { fontSize: 26, lineHeight: 32, fontFamily: font("Bold"), letterSpacing: -0.4 },
  title: { fontSize: 20, lineHeight: 26, fontFamily: font("Bold"), letterSpacing: -0.3 },
  card: { fontSize: 15, lineHeight: 20, fontFamily: font("SemiBold"), letterSpacing: -0.15 },
  body: { fontSize: 13, lineHeight: 19, fontFamily: font("Regular") },
  label: { fontSize: 13, lineHeight: 18, fontFamily: font("Medium") },
  small: { fontSize: 12, lineHeight: 17, fontFamily: font("Regular") },
  caption: { fontSize: 11, lineHeight: 15, fontFamily: font("Medium"), letterSpacing: 0.1 },
  micro: { fontSize: 10, lineHeight: 13, fontFamily: font("Bold"), letterSpacing: 0.7, textTransform: "uppercase" },
  number: { fontSize: 30, lineHeight: 36, fontFamily: font("Bold"), letterSpacing: -0.5 },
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
 * wide. On web the font shrinks (down to the same 0.6 floor) until the whole figure fits; phones keep the native fit. */
function useWebFit(on: boolean, style: StyleProp<TextStyle>, text: ReactNode) {
  const ref = useRef<ComponentRef<typeof Text>>(null);
  const [scale, setScale] = useState(1);
  const [seen, setSeen] = useState(text);
  if (seen !== text) {
    setSeen(text);
    setScale(1);
  }
  useLayoutEffect(() => {
    const el = ref.current as unknown as HTMLElement | null;
    if (!on || !el?.clientWidth || el.scrollWidth <= el.clientWidth + 1 || scale <= 0.6) return;
    setScale(Math.max(0.6, (scale * el.clientWidth) / el.scrollWidth - 0.01));
  }, [on, scale, text]);
  const size = StyleSheet.flatten(style)?.fontSize;
  return { ref, shrink: on && scale < 1 && size ? { fontSize: size * scale } : null };
}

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
      minimumFontScale={fit ? 0.6 : undefined}
      style={[look, shrink]}
    >
      {children}
    </Text>
  );
}
