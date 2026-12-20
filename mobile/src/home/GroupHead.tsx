import { memo } from "react";
import { StyleSheet, View } from "react-native";

import { groupLook } from "@/src/home/groupLook";
import { radius, space, useTheme } from "@/src/theme";
import { OrbImage } from "@/src/ui/OrbImage";
import { Txt } from "@/src/ui/Txt";

type Props = { gkey: string; name: string; at: number; ids: (string | null)[]; testID: string };

/**
 * Phase 79 REQ-1243 (ref 3): an All Reports group head as a frosted glass card holding a liquid orb in the group's palette
 * colour (existing icon set), the group's name and how many lines follow. Static (no wave) — it lives in a long list.
 */
export const GroupHead = memo(function GroupHead({ gkey, name, at, ids, testID }: Props) {
  const { colors, scheme } = useTheme();
  const look = groupLook(gkey, at, ids);
  return (
    <View style={[s.card, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim, borderTopColor: colors.gloss, boxShadow: scheme === "dark" ? "0 8px 20px rgba(0,0,0,0.35)" : "0 6px 16px rgba(15,39,51,0.08)" }]}>
      <View pointerEvents="none" style={[s.edge, { backgroundColor: colors.gloss }]} />
      <OrbImage tone={look.tone} icon={look.icon} size={44} testID={`orb-${testID}`} />
      <View style={s.grow}>
        <Txt v="card" lines={2} testID={testID}>
          {name}
        </Txt>
        <Txt v="caption" muted>
          {`${ids.length} ${ids.length === 1 ? "report" : "reports"}`}
        </Txt>
      </View>
    </View>
  );
});

const s = StyleSheet.create({
  card: { marginTop: space.lg, minHeight: 72, borderRadius: radius.lg, borderWidth: 1, paddingHorizontal: space.lg, paddingVertical: space.md, flexDirection: "row", alignItems: "center", gap: space.md },
  edge: { position: "absolute", top: 0, left: radius.lg, right: radius.lg, height: 1, opacity: 0.9 },
  grow: { flex: 1, gap: 2 },
});
