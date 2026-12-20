import { Linking, StyleSheet, View } from "react-native";

import { ChevronRight } from "@/src/icons";
import { LEGAL } from "@/src/brand";
import { space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** F-73b (19-CHANGES-5.6 §6–7, Play): Privacy Policy and Account delete, opened in the phone's own browser. */
const LINKS = [
  { id: "privacy", label: "Privacy Policy", url: LEGAL.privacy },
  { id: "delete-account", label: "Account delete karein", url: LEGAL.deleteAccount },
];

export function LegalLinks() {
  const { colors } = useTheme();
  return (
    <View style={[s.group, { borderTopColor: colors.divider }]}>
      {LINKS.map((l) => (
        <Press key={l.id} testID={`settings-${l.id}-link`} label={l.label} onPress={() => void Linking.openURL(l.url).catch(() => undefined)} style={s.row}>
          <Txt v="label" style={s.grow}>
            {l.label}
          </Txt>
          <ChevronRight size={18} color={colors.muted} />
        </Press>
      ))}
    </View>
  );
}

const s = StyleSheet.create({
  group: { marginTop: space.md, paddingTop: space.xs, borderTopWidth: StyleSheet.hairlineWidth },
  row: { flexDirection: "row", alignItems: "center", minHeight: 44, gap: space.md },
  grow: { flex: 1 },
});
