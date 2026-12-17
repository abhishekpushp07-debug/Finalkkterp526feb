import { LinearGradient } from "expo-linear-gradient";
import { Flag, ShieldCheck } from "@/src/icons";
import { StyleSheet, View } from "react-native";

import { LateTag } from "@/src/checking/LateTag";
import { lookOf } from "@/src/checking/look";
import type { Card } from "@/src/checking/types";
import { moment, show } from "@/src/format";
import { font, radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { ToneBubble } from "@/src/ui/ToneBubble";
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
    <View testID={testID} style={[s.badge, { backgroundColor: fill, borderColor: rim }]}>
      <LinearGradient pointerEvents="none" colors={[colors.rimSoft, "transparent"]} end={{ x: 0.5, y: 0.7 }} style={[StyleSheet.absoluteFill, s.pill]} />
      <Txt v="micro" color={ink}>
        {status}
      </Txt>
    </View>
  );
}

export function EntryCard({ card, onOpen, testID }: { card: Card; onOpen: () => void; testID: string }) {
  const { colors, tone, scheme } = useTheme();
  const { Icon, tone: key } = lookOf(card.module);
  const tint = tone[key];
  const where = [card.site, card.date ? show(card.date, "date") : null].filter(Boolean).join(" · ");
  const who = [card.by, card.at ? moment(card.at) : null].filter(Boolean).join(" · ");
  return (
    <Press
      testID={testID}
      glow={radius.md}
      onPress={onOpen}
      style={[
        s.card,
        { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim, boxShadow: scheme === "dark" ? "0 6px 18px rgba(0,0,0,0.35)" : "0 6px 18px rgba(15,39,51,0.07)" },
      ]}
    >
      <LinearGradient pointerEvents="none" colors={[`${tint}14`, "transparent"]} start={{ x: 0, y: 0 }} end={{ x: 0.7, y: 0.6 }} style={[StyleSheet.absoluteFill, s.round]} />
      <View style={s.top}>
        <ToneBubble icon={Icon} tone={key} size={40} />
        <View style={s.grow}>
          <Txt v="caption" color={tint} lines={1}>
            {card.type}
          </Txt>
          <Txt v="card" lines={2} testID={`${testID}-number`}>
            {card.number ?? card.party ?? card.type}
          </Txt>
        </View>
        <View style={s.right}>
          <Txt v="card" style={s.amount} testID={`${testID}-amount`}>
            {show(card.amount, "money2")}
          </Txt>
          <StatusBadge status={card.status} testID={`${testID}-status`} />
        </View>
      </View>
      {/* D-46: right under the status badge, on its own line so the number column keeps its width */}
      {card.late ? (
        <View style={s.late}>
          <LateTag late={card.late} testID={`${testID}-late`} />
        </View>
      ) : null}
      <View style={s.meta}>
        {card.party && card.number ? (
          <Txt v="label" lines={1} testID={`${testID}-party`}>
            {card.party}
          </Txt>
        ) : null}
        {where ? (
          <Txt v="small" muted lines={1} testID={`${testID}-where`}>
            {where}
          </Txt>
        ) : null}
        <View style={s.foot}>
          <Txt v="caption" muted lines={1} style={s.grow} testID={`${testID}-by`}>
            {who}
          </Txt>
          {card.can_decide ? (
            <View testID={`${testID}-can-decide`} style={[s.mark, { backgroundColor: colors.brandTertiary, borderColor: colors.bubbleRim }]}>
              <ShieldCheck size={12} color={colors.teal} strokeWidth={2.4} />
              <Txt v="caption" color={colors.teal}>
                Can decide
              </Txt>
            </View>
          ) : null}
        </View>
      </View>
      {card.flag_reason ? (
        <View testID={`${testID}-flag`} style={[s.flag, { backgroundColor: colors.amberGlass, borderColor: colors.amberRim }]}>
          <Flag size={13} color={colors.amberInk} strokeWidth={2.2} />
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
      ) : null}
    </Press>
  );
}

const s = StyleSheet.create({
  card: { borderRadius: radius.md, borderWidth: 1, padding: space.lg, gap: space.sm, overflow: "hidden" },
  round: { borderRadius: radius.md },
  top: { flexDirection: "row", alignItems: "center", gap: space.md },
  grow: { flex: 1 },
  right: { alignItems: "flex-end", gap: 4 },
  late: { alignItems: "flex-end", marginTop: -space.xs },
  amount: { fontFamily: font("Bold"), textAlign: "right", fontVariant: ["tabular-nums"] },
  meta: { gap: 2, paddingLeft: 52 },
  foot: { flexDirection: "row", alignItems: "center", gap: space.sm, marginTop: 2 },
  mark: { flexDirection: "row", alignItems: "center", gap: 4, height: 22, paddingHorizontal: space.sm, borderRadius: radius.pill, borderWidth: 1 },
  badge: { height: 22, paddingHorizontal: space.sm + 2, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", overflow: "hidden" },
  pill: { borderRadius: radius.pill },
  flag: { flexDirection: "row", gap: space.sm, borderRadius: radius.sm, borderWidth: 1, padding: space.md, marginLeft: 52 },
});
