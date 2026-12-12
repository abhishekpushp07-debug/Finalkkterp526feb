import { useRouter } from "expo-router";
import { StyleSheet, View } from "react-native";
import Svg, { Circle, Defs, LinearGradient, Stop } from "react-native-svg";

import { hindi, font, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

const SIZE = 44;

export function ProfileBubble({ name }: { name: string }) {
  const { colors } = useTheme();
  const router = useRouter();
  const initial = name.trim().charAt(0).toUpperCase();
  return (
    <Press testID="profile-bubble" label="Profile" onPress={() => router.push("/profile")} style={s.ball}>
      <Svg width={SIZE} height={SIZE} style={StyleSheet.absoluteFill}>
        <Defs>
          <LinearGradient id="me" x1="0" y1="0" x2="1" y2="1">
            <Stop offset="0" stopColor={colors.ringA} />
            <Stop offset="0.65" stopColor={colors.ringB} />
            <Stop offset="1" stopColor={colors.ringC} />
          </LinearGradient>
        </Defs>
        <Circle cx={SIZE / 2} cy={SIZE / 2} r={SIZE / 2 - 1.25} stroke="url(#me)" strokeWidth={2} fill="none" />
      </Svg>
      <View style={[s.face, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
        <Txt v="card" style={{ fontFamily: /[\u0900-\u097F]/.test(initial) ? hindi("Bold") : font("Bold") }}>
          {initial}
        </Txt>
      </View>
    </Press>
  );
}

const s = StyleSheet.create({
  ball: { width: SIZE, height: SIZE, alignItems: "center", justifyContent: "center" },
  face: { width: SIZE - 8, height: SIZE - 8, borderRadius: (SIZE - 8) / 2, borderWidth: 1, alignItems: "center", justifyContent: "center" },
});
