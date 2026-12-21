import { StyleSheet } from "react-native";

import { glassFace, type useTheme } from "@/src/theme";

type Colors = ReturnType<typeof useTheme>["colors"];
const R = 16;

/**
 * Phase 67 REQ-1004: a table is one frosted panel: the column line is its top, every line a part of it split by a hairline (no
 * box per line), the last line (or the website total) closes it. The total's hairline is the stronger one (REQ-1003).
 */
export function segment(colors: Colors, last: boolean, total?: boolean) {
  return [s.seg, { backgroundColor: colors.surfaceSecondary, borderColor: colors.glassEdge, borderTopColor: total ? colors.borderStrong : colors.divider }, last && [s.last, { boxShadow: colors.glassFoot || undefined }]];
}

export const panelTop = (colors: Colors) => [s.top, { ...glassFace(colors, colors.glassLine) }];

const s = StyleSheet.create({
  seg: { borderLeftWidth: 1, borderRightWidth: 1, borderTopWidth: StyleSheet.hairlineWidth },
  last: { borderBottomWidth: 1, borderBottomLeftRadius: R, borderBottomRightRadius: R },
  top: { borderWidth: 1, borderBottomWidth: 0, borderTopLeftRadius: R, borderTopRightRadius: R },
});
