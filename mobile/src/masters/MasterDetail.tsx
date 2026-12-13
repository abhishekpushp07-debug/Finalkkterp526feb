import { useRef, useState } from "react";
import { ActivityIndicator, ScrollView, StyleSheet, View } from "react-native";

import { useOnline } from "@/src/checking/online";
import { type MasterDef, type Row, type Saved, isOn, rowName } from "@/src/masters/data";
import { lineOf, staleOf } from "@/src/masters/held";
import { freshKey, sendChange } from "@/src/save";
import { radius, space, useTheme } from "@/src/theme";
import { LiquidFill } from "@/src/ui/Liquid";
import { Press } from "@/src/ui/Press";
import { Sheet } from "@/src/ui/Sheet";
import { Txt } from "@/src/ui/Txt";

type Props = { def: MasterDef; row: Row; onChange: () => void; onBanks: () => void; onDone: (message: string, gone?: boolean) => void; onStale: (line: string) => void; onClose: () => void };
type Ask = { action: "status" | "delete"; label: string } | null;

const show = (v: unknown) => (v === null || v === undefined || v === "" ? "—" : Array.isArray(v) ? `${v.length}` : typeof v === "boolean" ? (v ? "Haan" : "Nahi") : String(v));

/** One master row: every field as given, its status, and only the actions `can` allows; band / chalu and delete ask first (REQ-178, REQ-184, REQ-185). */
export function MasterDetail({ def, row, onChange, onBanks, onDone, onStale, onClose }: Props) {
  const { colors } = useTheme();
  const online = useOnline();
  const [ask, setAsk] = useState<Ask>(null);
  const [busy, setBusy] = useState(false);
  const [line, setLine] = useState<string | null>(null);
  // One key per confirmed action; kept when no answer came back so the resend is the same change.
  const [key, setKey] = useState<string | null>(null);
  const on = isOn(row);
  const can = def.can;

  const sending = useRef(false);
  const run = async (action: "status" | "delete", k: string) => {
    if (sending.current) return;
    sending.current = true;
    setBusy(true);
    setLine(null);
    const a =
      action === "status"
        ? await sendChange<Saved>(`/masters/${def.key}/${row.id}/status`, { stamp: row.stamp }, k)
        : await sendChange<Saved>(`/masters/${def.key}/${row.id}?stamp=${encodeURIComponent(row.stamp ?? "")}`, undefined, k, "DELETE");
    sending.current = false;
    setBusy(false);
    if (a.kind === "gone") return;
    if (a.kind === "quiet") return setLine("Thodi der me dobara");
    if (a.kind === "line") {
      if (staleOf(a)) return onStale(lineOf(a));
      setKey(a.dropped ? k : null);
      return setLine(lineOf(a));
    }
    setKey(null);
    if (!a.data.ok) return setLine((a.data.errors ?? []).join(" · "));
    onDone(a.data.message ?? "", action === "delete");
  };
  const confirm = () => {
    if (!ask) return;
    const k = key ?? freshKey();
    setKey(k);
    void run(ask.action, k);
  };

  const fields = def.fields.filter((f) => f.type !== "array" && f.type !== "object");
  return (
    <Sheet title={rowName(row)} onClose={onClose} testID="master-detail" tall>
      <ScrollView contentContainerStyle={s.body}>
        <View style={[s.badge, { backgroundColor: on ? colors.surfaceTertiary : colors.roseGlass, borderColor: on ? colors.bubbleRim : colors.roseRim }]}>
          <Txt v="caption" color={on ? colors.teal : colors.roseInk} testID="master-detail-status">
            {on ? "Chalu" : "Band"}
          </Txt>
        </View>
        {fields.map((f) => (
          <View key={f.key} style={[s.fact, { borderColor: colors.rim }]}>
            <Txt v="small" muted style={s.label}>
              {f.about || f.key}
            </Txt>
            <Txt v="label" style={s.value} testID={`master-detail-${f.key}`}>
              {show(f.key.endsWith("_id") && typeof row[f.key.slice(0, -3)] === "string" ? row[f.key.slice(0, -3)] : (row[f.key.replace(/_id$/, "_name")] ?? row[f.key]))}
            </Txt>
          </View>
        ))}
        {line ? (
          <View testID="master-detail-error" style={[s.line, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
            <Txt v="label" color={colors.roseInk}>
              {line}
            </Txt>
          </View>
        ) : null}
        {!online ? (
          <Txt v="label" color={colors.roseInk} testID="master-detail-offline">
            Internet nahi hai
          </Txt>
        ) : null}
        {ask ? (
          <View testID="master-confirm" style={[s.confirm, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
            <Txt v="card">{`${ask.label}: ${rowName(row)}?`}</Txt>
            <View style={s.actions}>
              <Press testID="master-confirm-no" onPress={() => setAsk(null)} style={[s.btn, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
                <Txt v="label">Nahi</Txt>
              </Press>
              <Press testID="master-confirm-yes" onPress={busy || !online ? undefined : confirm} style={[s.btn, { backgroundColor: colors.surfaceSecondary, borderColor: colors.roseInk }]}>
                {busy ? <ActivityIndicator color={colors.roseInk} /> : null}
                <Txt v="label" color={colors.roseInk}>
                  {key && line ? "Dobara bhejo" : ask.label}
                </Txt>
              </Press>
            </View>
          </View>
        ) : (
          <View style={s.actions}>
            {can.change ? (
              <Press testID="master-change" onPress={online ? onChange : undefined} style={[s.btn, s.clip, { backgroundColor: colors.border, borderColor: colors.rim }]}>
                {online ? <LiquidFill round={23} /> : null}
                <Txt v="label" color={colors.ink}>
                  Badlo
                </Txt>
              </Press>
            ) : null}
            {can.status ? (
              <Press testID="master-status" onPress={() => setAsk({ action: "status", label: on ? "Band karo" : "Chalu karo" })} style={[s.btn, { backgroundColor: colors.surfaceTertiary, borderColor: colors.bubbleRim }]}>
                <Txt v="label">{on ? "Band karo" : "Chalu karo"}</Txt>
              </Press>
            ) : null}
            {can.delete ? (
              <Press testID="master-delete" onPress={() => setAsk({ action: "delete", label: "Delete" })} style={[s.btn, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
                <Txt v="label" color={colors.roseInk}>
                  Delete
                </Txt>
              </Press>
            ) : null}
            {def.key === "party" ? (
              <Press testID="master-banks" onPress={onBanks} style={[s.btn, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
                <Txt v="label">Bank accounts</Txt>
              </Press>
            ) : null}
          </View>
        )}
      </ScrollView>
    </Sheet>
  );
}

const s = StyleSheet.create({
  body: { paddingHorizontal: space.xl, paddingBottom: space.xl, gap: space.sm },
  badge: { alignSelf: "flex-start", height: 26, paddingHorizontal: space.md, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center" },
  fact: { flexDirection: "row", gap: space.md, paddingVertical: space.sm, borderBottomWidth: 1 },
  label: { flex: 1 },
  value: { flex: 1.4, textAlign: "right" },
  line: { borderRadius: radius.md, borderWidth: 1, padding: space.md },
  confirm: { borderRadius: radius.lg, borderWidth: 1, padding: space.lg, gap: space.md },
  actions: { flexDirection: "row", flexWrap: "wrap", gap: space.sm, paddingTop: space.sm },
  clip: { overflow: "hidden" },
  btn: { minHeight: 46, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, borderColor: "transparent", flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.xs, flexGrow: 1 },
});
