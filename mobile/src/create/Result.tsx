import { CircleCheck, Flag } from "@/src/icons";
import { StyleSheet, View } from "react-native";

import { type Jaanch, type Saved, type Shown, warningOf } from "@/src/create/model";
import { show } from "@/src/format";
import type { Kind } from "@/src/report/types";
import { radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** The website's own words, top to bottom (REQ-909, REQ-917). */
export function Errors({ lines, testID }: { lines: string[]; testID: string }) {
  const { colors } = useTheme();
  if (!lines.length) return null;
  return (
    <View testID={testID} style={[s.box, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
      {lines.map((l, i) => (
        <Txt key={i} v="label" color={colors.roseInk} testID={`${testID}-${i}`}>
          {l}
        </Txt>
      ))}
    </View>
  );
}

const cell = (p: Shown) => (typeof p.value === "number" || p.kind?.startsWith("money") ? show(p.value as number, (p.kind as Kind) ?? "money2") : String(p.value ?? "—"));

/** Jaanch's answer: the website's figures exactly as sent, or its `note` (checks_only), its warning with "Phir bhi save". */
export function Preview({ answer, onConfirm }: { answer: Jaanch; onConfirm: () => void }) {
  const { colors } = useTheme();
  const warn = warningOf(answer);
  return (
    <View style={s.gap}>
      {answer.mode === "checks_only" && answer.note ? (
        <Txt v="label" muted testID="create-note">
          {answer.note}
        </Txt>
      ) : null}
      {answer.ok && answer.preview?.length ? (
        <View testID="create-preview" style={[s.box, { backgroundColor: colors.bubble, borderColor: colors.rim }]}>
          {answer.preview.map((p, i) => (
            <View key={i} style={s.pair} testID={`create-preview-${i}`}>
              <Txt v="small" muted style={s.grow}>
                {p.label}
              </Txt>
              <Txt v="label" style={s.num}>
                {cell(p)}
              </Txt>
            </View>
          ))}
        </View>
      ) : null}
      {warn ? (
        <View testID="create-warning" style={[s.box, { backgroundColor: colors.amberGlass, borderColor: colors.rim }]}>
          <View style={s.pair}>
            <Flag size={16} color={colors.amberInk} />
            <Txt v="label" color={colors.amberInk} style={s.grow}>
              {warn.message}
            </Txt>
          </View>
          {(warn.matches ?? []).map((m, i) => (
            <Txt key={i} v="small" testID={`create-warning-match-${i}`}>
              {typeof m === "string" ? m : Object.values(m as object).filter((x) => typeof x === "string" || typeof x === "number").join(" · ")}
            </Txt>
          ))}
          <Press testID="create-confirm" label="Phir bhi save" onPress={onConfirm} style={[s.pill, { borderColor: colors.amberInk }]}>
            <Txt v="label">Phir bhi save</Txt>
          </Press>
        </View>
      ) : null}
    </View>
  );
}

/** Save `ok`: the website's message and entry number, and a way to open the saved entry (REQ-918). */
export function SavedCard({ saved, onOpen, onAgain }: { saved: Saved; onOpen: () => void; onAgain: () => void }) {
  const { colors } = useTheme();
  return (
    <View testID="create-saved" style={[s.box, s.gap, { backgroundColor: colors.bubble, borderColor: colors.teal }]}>
      <View style={s.pair}>
        <CircleCheck size={20} color={colors.onSurface} />
        <Txt v="title" testID="create-saved-number" style={s.grow}>
          {saved.entry?.number ?? ""}
        </Txt>
      </View>
      <Txt v="label" testID="create-saved-message">
        {saved.message ?? ""}
      </Txt>
      <View style={s.pair}>
        <Press testID="create-saved-open" label="Entry kholo" onPress={onOpen} style={[s.pill, { borderColor: colors.rim }]}>
          <Txt v="label">Entry kholo</Txt>
        </Press>
        <Press testID="create-saved-again" label="Ek aur" onPress={onAgain} style={[s.pill, { borderColor: colors.rim }]}>
          <Txt v="label">Ek aur</Txt>
        </Press>
      </View>
    </View>
  );
}

const s = StyleSheet.create({
  gap: { gap: space.md },
  box: { borderRadius: radius.md, borderWidth: 1, padding: space.md, gap: space.sm },
  pair: { flexDirection: "row", alignItems: "center", gap: space.sm },
  grow: { flex: 1 },
  num: { fontVariant: ["tabular-nums"] },
  pill: { minHeight: 44, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, alignItems: "center", justifyContent: "center" },
});
