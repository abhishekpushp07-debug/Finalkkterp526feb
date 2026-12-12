import { BlurView } from "expo-blur";
import { LinearGradient } from "expo-linear-gradient";
import type { ComponentRef, ReactNode, RefObject } from "react";
import { Platform, type StyleProp, StyleSheet, View, type ViewStyle } from "react-native";

import { radius, useTheme } from "@/src/theme";

export type Target = RefObject<ComponentRef<typeof View> | null>;

const REAL_BLUR = Platform.OS !== "android" || Number(Platform.Version) >= 31;

type CardProps = { style?: StyleProp<ViewStyle>; testID?: string; children?: ReactNode };

export function GlassCard({ style, testID, children }: CardProps) {
  const { colors, scheme } = useTheme();
  return (
    <View
      testID={testID}
      style={[
        s.card,
        { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim, boxShadow: scheme === "dark" ? "0 6px 18px rgba(0,0,0,0.35)" : "0 6px 18px rgba(15,39,51,0.07)" },
        style,
      ]}
    >
      <LinearGradient pointerEvents="none" colors={[colors.rimSoft, "transparent"]} end={{ x: 0.5, y: 0.55 }} style={[StyleSheet.absoluteFill, s.round]} />
      {children}
    </View>
  );
}

type BarProps = { kind: "bar" | "sheet"; target?: Target; style?: StyleProp<ViewStyle>; children: ReactNode };

export function GlassBar({ kind, target, style, children }: BarProps) {
  const { colors, scheme } = useTheme();
  const fill = kind === "bar" ? colors.bar : colors.sheet;
  if (!REAL_BLUR) return <View style={[{ backgroundColor: colors.sheet }, style]}>{children}</View>;
  return (
    <View style={[s.clip, style]}>
      <BlurView
        intensity={kind === "bar" ? 40 : 55}
        tint={scheme}
        blurMethod="dimezisBlurViewSdk31Plus"
        blurTarget={Platform.OS === "android" ? target : undefined}
        style={StyleSheet.absoluteFill}
      />
      <View pointerEvents="none" style={[StyleSheet.absoluteFill, { backgroundColor: fill }]} />
      {children}
    </View>
  );
}

const s = StyleSheet.create({
  card: { borderRadius: radius.md, borderWidth: 1 },
  round: { borderRadius: radius.md },
  clip: { overflow: "hidden" },
});
