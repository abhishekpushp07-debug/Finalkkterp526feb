import { useId } from "react";
import { useRouter } from "expo-router";
import { StyleSheet, View } from "react-native";
import Svg, { Circle, Defs, LinearGradient, Stop } from "react-native-svg";

import { hindi, font, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Sheen } from "@/src/ui/Sheen";
import { Txt } from "@/src/ui/Txt";

/** The person's initial in a glossy bubble inside the story-style gradient ring. */
export function Avatar({ name, size = 44, testID }: { name: string; size?: number; testID?: string }) {
  const { colors } = useTheme();
  const gid = `g${useId().replace(/[^a-zA-Z0-9]/g, "")}`;
  const initial = name.trim().charAt(0).toUpperCase();
  const ring = size > 56 ? 3 : 2;
  const face = size - (size > 56 ? 12 : 8);
  return (
    <View testID={testID} style={[s.ball, { width: size, height: size }]}>
      <Svg width={size} height={size} style={StyleSheet.absoluteFill}>
        <Defs>
          <LinearGradient id={gid} x1="0" y1="0" x2="1" y2="1">
            <Stop offset="0" stopColor={colors.ringA} />
            <Stop offset="0.65" stopColor={colors.ringB} />
            <Stop offset="1" stopColor={colors.ringC} />
          </LinearGradient>
        </Defs>
        <Circle cx={size / 2} cy={size / 2} r={size / 2 - ring / 2} stroke={`url(#${gid})`} strokeWidth={ring} fill="none" />
      </Svg>
      <View style={[s.face, { width: face, height: face, borderRadius: face / 2, backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
        <Sheen size={face} />
        <Txt v={size > 56 ? "display" : "card"} style={{ fontFamily: /[\u0900-\u097F]/.test(initial) ? hindi("Bold") : font("Bold") }}>
          {initial}
        </Txt>
      </View>
    </View>
  );
}

export function ProfileBubble({ name }: { name: string }) {
  const router = useRouter();
  return (
    <Press testID="profile-bubble" label="Profile" onPress={() => router.push("/profile")}>
      <Avatar name={name} />
    </Press>
  );
}

const s = StyleSheet.create({
  ball: { alignItems: "center", justifyContent: "center" },
  face: { borderWidth: 1, alignItems: "center", justifyContent: "center", overflow: "hidden" },
});
