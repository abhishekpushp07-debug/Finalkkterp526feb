import type { FlashListRef } from "@shopify/flash-list";
import { type RefObject, useEffect } from "react";
import { StyleSheet, View } from "react-native";

import type { Block } from "@/src/report/types";
import { gutter, radius, space, useTheme } from "@/src/theme";
import { HScroll } from "@/src/ui/HScroll";
import { Press } from "@/src/ui/Press";
import { resetShrink } from "@/src/ui/headShrink";
import { Txt } from "@/src/ui/Txt";

/**
 * Phase 69 REQ-1042 (interpreted): a report with 3 or more website `heading` blocks gets a small "Hisse" row of those
 * headings (website words, website order); a tap scrolls the list to that heading. The block order never changes.
 */
export const headingsOf = (blocks: Block[]) => blocks.flatMap((b, i) => (b.type === "heading" ? [{ i, text: b.text }] : []));

/** The jump to block `b-<i>` (just under the title bar); also a new report opens with the full header (REQ-1048). */
export function useJump<T extends { id: string }>(listRef: RefObject<FlashListRef<T> | null>, items: T[], id: string, top: number) {
  useEffect(() => resetShrink(), [id]);
  return (i: number) => {
    const go = () => listRef.current?.scrollToIndex({ index: Math.max(0, items.findIndex((it) => it.id === `b-${i}`)), animated: true, viewOffset: -(top + space.lg) });
    go();
    setTimeout(go, 700); // Phase 76: once the rows on the way are measured (tiles now hug their content), land exactly on the heading
  };
}

export function Hisse({ blocks, onJump }: { blocks: Block[]; onJump: (index: number) => void }) {
  const { colors } = useTheme();
  const heads = headingsOf(blocks);
  if (heads.length < 3) return null;
  return (
    <View style={s.wrap} testID="report-hisse">
      <Txt v="micro" muted style={s.name}>
        Hisse
      </Txt>
      <View style={s.bleed}>
        <HScroll contentContainerStyle={s.row}>
          {heads.map((h) => (
            <Press key={h.i} testID={`report-hisse-${h.i}`} slop={{ top: 6, bottom: 6 }} onPress={() => onJump(h.i)} style={[s.chip, { borderColor: colors.rim }]}>
              <Txt v="caption" color={colors.onSurfaceSecondary}>
                {h.text}
              </Txt>
            </Press>
          ))}
        </HScroll>
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { gap: space.xs },
  name: { marginTop: space.xs },
  bleed: { marginHorizontal: -gutter },
  row: { gap: space.sm, paddingHorizontal: gutter },
  chip: { height: 30, paddingHorizontal: space.md, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center" },
});
