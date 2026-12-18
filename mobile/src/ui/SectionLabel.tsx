import { StyleSheet, View } from "react-native";

import { space, useTheme } from "@/src/theme";
import { Txt } from "@/src/ui/Txt";

/** D-58: a section's small-caps Caption label followed by a hairline to the right edge (same words as before). */
export function SectionLabel({ text, testID }: { text: string; testID?: string }) {
  const { colors } = useTheme();
  return (
    <View style={s.row}>
      <Txt v="caps" muted testID={testID}>
        {text}
      </Txt>
      <View style={[s.hair, { backgroundColor: colors.borderStrong }]} />
    </View>
  );
}

const s = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", gap: space.sm },
  hair: { flex: 1, height: StyleSheet.hairlineWidth },
});
