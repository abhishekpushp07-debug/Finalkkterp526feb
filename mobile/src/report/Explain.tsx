import Info from "lucide-react-native/icons/info";
import { type ReactNode, useState } from "react";
import { StyleSheet, View } from "react-native";

import { ChevronDown } from "@/src/icons";
import { space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

export { explainTexts, leadNotes } from "@/src/report/lead";

/** Phase 68 REQ-1021: the collapsed "ⓘ Yeh report kya batata hai" row; open, the website words whole (lead.ts). */
export function Explain({
  texts,
  testID,
  side,
}: {
  texts: string[];
  testID: string;
  side?: ReactNode;
}) {
  const { colors } = useTheme();
  const [open, setOpen] = useState(false);
  if (!texts.length) return side ?? null;
  return (
    <View style={s.wrap}>
      {/* Phase 68: the row shares its line with "N cards open aage" (one line of text above the first figure, not two) */}
      <View style={s.line}>
        <Press
          testID={testID}
          label="Yeh report kya batata hai"
          slop={{ top: 6, bottom: 6 }}
          state={{ selected: open }}
          onPress={() => setOpen((o) => !o)}
          style={s.row}
        >
          <Info
            size={14}
            strokeWidth={1.75}
            color={colors.onSurfaceSecondary}
          />
          <Txt v="caption" color={colors.onSurfaceSecondary} style={s.grow}>
            Yeh report kya batata hai
          </Txt>
          <ChevronDown
            size={14}
            color={colors.muted}
            style={open ? s.flip : undefined}
          />
        </Press>
        {side}
      </View>
      {open
        ? texts.map((t, i) => (
            <Txt
              key={`${i}-${t.slice(0, 12)}`}
              v="small"
              muted
              testID={`${testID}-text-${i}`}
            >
              {t}
            </Txt>
          ))
        : null}
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { gap: space.sm, marginTop: space.xs },
  line: {
    flexDirection: "row",
    flexWrap: "wrap",
    alignItems: "center",
    columnGap: space.md,
    rowGap: 12, // the ⓘ row's 44 px tap area (−6 above and below) never reaches a wrapped "N cards open aage"
  },
  row: {
    minHeight: 44, // REQ-1162: 44 px to tap, the line still takes 32
    marginVertical: -6,
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    alignSelf: "flex-start",
  },
  grow: { flexShrink: 1 },
  flip: { transform: [{ rotate: "180deg" }] },
});
