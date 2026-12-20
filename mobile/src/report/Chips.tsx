import { StyleSheet, View } from "react-native";

import { deIso } from "@/src/format";
import { X } from "@/src/icons";
import type { ReportAnswer } from "@/src/report/types";
import { gutter, radius, space, useTheme } from "@/src/theme";
import { HScroll } from "@/src/ui/HScroll";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

type Props = { chips: ReportAnswer["applied"]["filters"]; open: (key: string) => void; clear?: (key: string) => (() => void) | null };

/**
 * Phase 69 REQ-1040: the website's applied filters in one horizontal line under the header. Tap = that filter's panel;
 * × (only where clearedParams allows) = clear it and read again. The chip's own text stays exactly "Label: text".
 */
export function FilterChips({ chips, open, clear }: Props) {
  const { colors } = useTheme();
  if (!chips.length) return null;
  return (
    <View style={s.bleed} testID="report-chips">
      <HScroll contentContainerStyle={s.chips}>
        {chips.map((f) => {
          const off = clear?.(f.key) ?? null;
          return (
            <View key={f.key} style={[s.chip, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
              <Press testID={`report-filter-${f.key}`} slop={{ top: 6, bottom: 6 }} onPress={() => open(f.key)} style={[s.label, off ? s.tight : null]}>
                <Txt v="caption">{`${f.label}: ${deIso(f.text)}`}</Txt>
              </Press>
              {off ? (
                <Press testID={`report-chip-clear-${f.key}`} label={`${f.label} hatao`} slop={{ top: 6, bottom: 6, right: 6 }} onPress={off} style={s.x}>
                  <X size={14} color={colors.onSurfaceSecondary} />
                </Press>
              ) : null}
            </View>
          );
        })}
      </HScroll>
    </View>
  );
}

const s = StyleSheet.create({
  bleed: { marginHorizontal: -gutter },
  chips: { height: 44, alignItems: "center", gap: space.sm, paddingHorizontal: gutter },
  chip: { height: 32, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", alignItems: "center" },
  label: { height: 44, marginVertical: -6, paddingHorizontal: space.md, justifyContent: "center" }, // REQ-1162: 44 tall, the pill stays 32
  tight: { paddingRight: 2 },
  x: { height: 44, width: 44, marginVertical: -6, marginLeft: -8, marginRight: -8, alignItems: "center", justifyContent: "center" },
});
