import { useEffect } from "react";
import { BackHandler, Pressable, StyleSheet, View } from "react-native";

import { radius, space, useTheme } from "@/src/theme";
import { LiquidFill } from "@/src/ui/Liquid";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** "Form chhod dein?" (REQ-923): Ruko keeps every box; Chhodo leaves. Android Back = Ruko. */
export function Leave({ onStay, onLeave }: { onStay: () => void; onLeave: () => void }) {
  const { colors } = useTheme();
  useEffect(() => {
    const sub = BackHandler.addEventListener("hardwareBackPress", () => {
      onStay();
      return true;
    });
    return () => sub.remove();
  }, [onStay]);
  return (
    <View style={[StyleSheet.absoluteFill, s.center, { backgroundColor: colors.scrim }]} testID="create-leave">
      <Pressable style={StyleSheet.absoluteFill} onPress={onStay} accessibilityLabel="Ruko" testID="create-leave-scrim" />
      <View style={[s.box, { backgroundColor: colors.sheet, borderColor: colors.rim, boxShadow: `0 0 24px ${colors.bubbleGlow}` }]}>
        <Txt v="title" testID="create-leave-title">
          Form chhod dein?
        </Txt>
        <Txt v="small" muted>
          Bhare hue box mit jayenge.
        </Txt>
        <View style={s.row}>
          <Press testID="create-leave-stay" label="Ruko" onPress={onStay} style={[s.answer, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
            <Txt v="card">Ruko</Txt>
          </Press>
          <Press testID="create-leave-go" label="Chhodo" onPress={onLeave} style={[s.answer, { borderColor: colors.rim }]}>
            <LiquidFill round={24} />
            <Txt v="card" color={colors.ink}>
              Chhodo
            </Txt>
          </Press>
        </View>
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  center: { alignItems: "center", justifyContent: "center", padding: space.xl },
  box: { width: "100%", maxWidth: 360, borderRadius: radius.lg, borderWidth: 1, padding: space.xl, gap: space.md },
  row: { flexDirection: "row", gap: space.md, marginTop: space.sm },
  answer: { flex: 1, height: 48, borderRadius: 24, borderWidth: 1, alignItems: "center", justifyContent: "center", overflow: "hidden" },
});
