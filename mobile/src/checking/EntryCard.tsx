import { Flag, ShieldCheck } from "@/src/icons";
import { memo, useMemo } from "react";
import { Pressable, StyleSheet, View } from "react-native";

import { LateTag } from "@/src/checking/LateTag";
import { lookOf } from "@/src/checking/look";
import type { Card } from "@/src/checking/types";
import { show } from "@/src/format";
import { font, glassFace, radius, space, useTheme } from "@/src/theme";
import { Txt } from "@/src/ui/Txt";

export function StatusBadge({ status, testID }: { status: string | null | undefined; testID: string }) {
  const { colors } = useTheme();
  if (!status) return null;
  const flagged = status === "flagged";
  const rejected = status === "rejected";
  const ink = rejected ? colors.roseInk : flagged ? colors.amberInk : colors.info;
  const fill = rejected ? colors.roseGlass : flagged ? colors.amberGlass : colors.tileSky;
  const rim = rejected ? colors.roseRim : flagged ? colors.amberRim : colors.rim;
  return (
    <View testID={testID} style={[s.badge, { backgroundColor: fill, borderColor: rim, borderTopColor: colors.rimSoft }]}>
      <Txt v="micro" color={ink}>
        {status}
      </Txt>
    </View>
  );
}

/**
 * Phase 86 REQ-1380: label (type · number) · hero amount · one line (party · site · date) · status chips; website fields
 * only. Who / when it was written (and every other field) is in the entry itself.
 */
export const EntryCard = memo(function EntryCard({ card, onOpen, testID }: { card: Card; onOpen: (card: Card) => void; testID: string }) {
  const { colors, tone, scheme } = useTheme(); // F-86b: a light bubble (no gradient / sheen layers) — each recycled cell re-draws cheaply
  const { Icon, tone: key } = lookOf(card.module);
  const tint = tone[key];
  const glyph = useMemo(() => <Icon size={17} color={tint} />, [Icon, tint]); // a recycled cell of the same kind skips re-drawing the svg
  const where = [card.site, card.date ? show(card.date, "date") : null].filter(Boolean).join(" · ");
  return (
    <Pressable testID={testID} accessibilityRole="button" onPress={() => onOpen(card)} style={({ pressed }) => [s.card, glassFace(colors, colors.glassLine || colors.glassLift), pressed && { borderColor: colors.roseRim, borderTopColor: colors.roseRim, opacity: 0.85 }]}>
      <View style={s.top}>
        <View style={[s.bubble, { backgroundColor: `${tint}${scheme === "light" ? "1F" : "33"}`, borderColor: `${tint}40`, borderTopColor: colors.rimSoft }]}>
          {glyph}
        </View>
        <Txt v="small" color={tint} lines={1} style={s.grow}>
          {`${card.type}\u00A0·\u00A0`}
          <Txt v="small" color={colors.onSurfaceSecondary} testID={`${testID}-number`}>
            {card.number ?? card.party ?? card.type}
          </Txt>
        </Txt>
      </View>
      <View style={s.hero}>
        <Txt v="title" style={[s.amount, s.grow]} lines={1} testID={`${testID}-amount`}>
          {show(card.amount, "money2")}
        </Txt>
        <StatusBadge status={card.status} testID={`${testID}-status`} />
      </View>
      <View style={s.line}>
        {card.party && card.number ? (
          <Txt v="small" lines={1} style={s.party} testID={`${testID}-party`}>
            {card.party}
          </Txt>
        ) : null}
        {where ? (
          <Txt v="small" muted lines={1} style={s.grow} testID={`${testID}-where`}>
            {card.party && card.number ? `\u00A0·\u00A0${where}` : where}
          </Txt>
        ) : null}
      </View>
      {card.late || card.can_decide ? <Chips card={card} testID={testID} /> : null}
      {card.flag_reason ? <FlagBox card={card} testID={testID} /> : null}
    </Pressable>
  );
}); // F-86b: memoised like All Reports' ReportItem — a recycled cell re-draws only when its entry changes

/** The website's late tag and "can decide" as one quiet chip row under the line (the status chip sits by the hero). */
function Chips({ card, testID }: { card: Card; testID: string }) {
  const { colors } = useTheme();
  const shield = useMemo(() => <ShieldCheck size={12} color={colors.teal} />, [colors.teal]);
  return (
    <View style={s.chips}>
      {card.late ? <LateTag late={card.late} testID={`${testID}-late`} /> : null}
      {card.can_decide ? (
        <View testID={`${testID}-can-decide`} accessibilityLabel="Can decide" style={[s.mark, { backgroundColor: colors.brandTertiary, borderColor: colors.bubbleRim }]}>
          {shield}
        </View>
      ) : null}
    </View>
  );
}

function FlagBox({ card, testID }: { card: Card; testID: string }) {
  const { colors } = useTheme();
  return (
    <View testID={`${testID}-flag`} style={[s.flag, { backgroundColor: colors.amberGlass, borderColor: colors.amberRim }]}>
      <Flag size={13} color={colors.amberInk} />
      <View style={s.grow}>
        <Txt v="small" color={colors.onSurface} lines={3}>
          {card.flag_reason}
        </Txt>
        {card.flagged_by ? (
          <Txt v="caption" color={colors.amberInk}>
            {card.flagged_by}
          </Txt>
        ) : null}
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  card: { borderRadius: radius.md, borderWidth: 1, padding: space.lg, gap: space.sm, overflow: "hidden", marginBottom: space.md }, // F-86b: the gap rides on the card (no separator view per cell)
  bubble: { width: 36, height: 36, borderRadius: 18, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  top: { flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1, flexShrink: 1 },
  hero: { flexDirection: "row", alignItems: "center", gap: space.sm, minHeight: 34 },
  chips: { flexDirection: "row", alignItems: "center", gap: 6, flexShrink: 0 },
  amount: { fontFamily: font("Bold"), fontVariant: ["tabular-nums"] },
  line: { flexDirection: "row", alignItems: "center" },
  party: { flexShrink: 1, maxWidth: "60%" },
  mark: { flexDirection: "row", alignItems: "center", justifyContent: "center", width: 26, height: 22, borderRadius: radius.pill, borderWidth: 1 },
  badge: { height: 22, paddingHorizontal: space.sm + 2, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", overflow: "hidden" },
  flag: { flexDirection: "row", gap: space.sm, borderRadius: radius.sm, borderWidth: 1, padding: space.md },
});
