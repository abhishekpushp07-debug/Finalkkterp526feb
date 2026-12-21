import { StyleSheet, View } from "react-native";

import { GlassArt } from "@/src/delight/GlassArt";
import { Pin } from "@/src/icons";
import { space } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Txt } from "@/src/ui/Txt";

/** Phase 81 REQ-1285: Home with no pins (the website sent an empty list) — one compact glass row: the droplet + a kind line. */
export function NoPins() {
  return (
    <GlassCard testID="pinned-empty" style={s.card}>
      <GlassArt icon={Pin} size={52} />
      <View style={s.text}>
        <Txt v="label" testID="pinned-empty-line">
          Abhi koi report pin nahi
        </Txt>
        <Txt v="caption" muted testID="pinned-empty-kind">
          Report kholkar upar pin dabaiye — woh yahan dikhegi
        </Txt>
      </View>
    </GlassCard>
  );
}

const s = StyleSheet.create({
  card: { flexDirection: "row", alignItems: "center", gap: space.md, paddingVertical: space.md, paddingHorizontal: space.lg },
  text: { flex: 1, gap: 2 },
});
