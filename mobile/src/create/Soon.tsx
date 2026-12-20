import { StyleSheet, View } from "react-native";

import { Clock } from "@/src/icons";
import { radius, space, useTheme } from "@/src/theme";
import { Empty } from "@/src/ui/Empty";
import { Frame } from "@/src/ui/Frame";
import { Txt } from "@/src/ui/Txt";

/**
 * Phase 64 (REQ-941): the entry forms are parked. The "+" sheet shows one muted row in their place; it is not a button and
 * makes no `/create` call. The masters rows below it stay as they were (REQ-942).
 */
export function EntrySoon() {
  const { colors } = useTheme();
  return (
    <View
      testID="plus-entry-soon"
      accessible
      accessibilityLabel="Entry — coming soon"
      accessibilityState={{ disabled: true }}
      onStartShouldSetResponder={() => true}
      style={[s.row, { borderColor: colors.rim }]}
    >
      <Clock size={18} color={colors.muted} />
      <Txt v="label" muted lines={1}>
        Entry — coming soon
      </Txt>
    </View>
  );
}

/** Phase 64 (REQ-944): a direct `/create/...` address lands here; no form is fetched and nothing is sent. */
export function SoonScreen() {
  return (
    <Frame testID="create" title="Nayi entry" back>
      <Empty testID="create-soon" line="Entry coming soon" />
    </Frame>
  );
}

const s = StyleSheet.create({
  row: { width: "100%", minHeight: 48, marginBottom: space.sm, paddingHorizontal: space.md, borderRadius: radius.md, borderWidth: 1, borderStyle: "dashed", flexDirection: "row", alignItems: "center", gap: space.sm },
});
