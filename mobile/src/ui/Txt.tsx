import type { ReactNode } from "react";
import { type StyleProp, Text, type TextStyle } from "react-native";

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

export function Txt({ v = "body", color, muted, lines, fit, style, testID, children }: Props) {
  const { colors } = useTheme();
  return (
    <Text
      testID={testID}
      numberOfLines={fit ? 1 : lines}
      adjustsFontSizeToFit={fit}
      minimumFontScale={fit ? 0.6 : undefined}
      style={[VARIANTS[v], { color: color ?? (muted ? colors.muted : colors.onSurface), fontVariant: ["tabular-nums"] }, style]}
    >
      {children}
    </Text>
  );
}
