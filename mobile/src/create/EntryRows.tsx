import { useRouter } from "expo-router";
import { PencilLine } from "@/src/icons";
import { StyleSheet, View } from "react-native";

import type { CType } from "@/src/create/model";
import { useLoad } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Bone } from "@/src/ui/Shimmer";
import { ToneBubble } from "@/src/ui/ToneBubble";
import { Txt } from "@/src/ui/Txt";

/**
 * Phase 63 (REQ-900, REQ-901): the entry types this person may create, from `GET /create`, in the website's order with its
 * names and `about`, above the masters rows. An empty `types[]` (or any refusal) draws nothing; the masters rows stay.
 */
export function EntryRows({ close }: { close: () => void }) {
  const { colors } = useTheme();
  const router = useRouter();
  const [types] = useLoad<{ types: CType[] }>("/create");
  if (types.kind === "loading") return <Bone style={s.bone} />;
  if (types.kind !== "ok" || !types.data.types.length) return null;
  return (
    <View style={s.list} testID="plus-entries">
      {types.data.types.map((t) => (
        <Press
          key={t.key}
          testID={`plus-entry-${t.key}`}
          label={t.name}
          onPress={() => {
            close();
            router.push(`/create/${t.key}`);
          }}
          glow={radius.md}
          style={[s.row, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim }]}
        >
          <ToneBubble icon={PencilLine} tone="teal" size={30} shadow={false} />
          <View style={s.grow}>
            <Txt v="label" lines={1}>
              {t.name}
            </Txt>
            {t.about ? (
              <Txt v="caption" muted lines={1}>
                {t.about}
              </Txt>
            ) : null}
          </View>
        </Press>
      ))}
    </View>
  );
}

const s = StyleSheet.create({
  list: { width: "100%", gap: space.sm, marginBottom: space.sm },
  row: { minHeight: 56, paddingHorizontal: space.sm + 2, paddingVertical: 6, borderRadius: radius.md, borderWidth: 1, flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
  bone: { width: "100%", height: 56 },
});
