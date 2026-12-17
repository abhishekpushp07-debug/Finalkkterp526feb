import { StyleSheet, View } from "react-native";

import type { Card } from "@/src/checking/types";
import { indiaTime } from "@/src/format";
import { Clock } from "@/src/icons";
import { radius, space, useTheme } from "@/src/theme";
import { Txt } from "@/src/ui/Txt";

/** D-46 (5.3 §4): a small calm tag — the website's `late.text` · `written_at` in India time; nothing when `late` is null. */
export function LateTag({ late, testID }: { late: Card["late"]; testID: string }) {
  const { colors } = useTheme();
  if (!late || !late.text) return null;
  const line = [late.text, late.written_at ? indiaTime(late.written_at) : ""].filter(Boolean).join(" · ");
  return (
    <View testID={testID} accessibilityLabel={line} style={[s.tag, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
      <Clock size={11} color={colors.muted} strokeWidth={2.2} />
      <Txt v="caption" muted lines={1}>
        {line}
      </Txt>
    </View>
  );
}

const s = StyleSheet.create({
  tag: { flexDirection: "row", alignItems: "center", gap: 4, minHeight: 22, paddingHorizontal: space.sm, borderRadius: radius.pill, borderWidth: 1 },
});
