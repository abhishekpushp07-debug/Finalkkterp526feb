import { useLocalSearchParams } from "expo-router";
import { Landmark, Save } from "lucide-react-native";
import { useRef, useState } from "react";
import { ActivityIndicator, StyleSheet, View } from "react-native";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { useOnline } from "@/src/checking/online";
import type { Field, Saved } from "@/src/masters/data";
import { lineOf } from "@/src/masters/held";
import { MasterField } from "@/src/masters/MasterField";
import { freshKey, sendChange } from "@/src/save";
import { useLoad } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { Frame, useHeadHeight } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { Problem } from "@/src/ui/Problem";
import { toast } from "@/src/ui/Toast";
import { Txt } from "@/src/ui/Txt";

type Account = { id?: string; banking_name?: string; bank_name?: string; account_no?: string; ifsc?: string; branch?: string; is_main?: boolean };

// The website's own party-bank form (PartyBank: banking name, bank, account no. required; IFSC, branch, main optional); /masters sends no schema for it.
const FIELDS: Field[] = [
  { key: "banking_name", type: "string", required: true, choices: null, about: "Banking name" },
  { key: "bank_name", type: "string", required: true, choices: null, about: "Bank" },
  { key: "account_no", type: "string", required: true, choices: null, about: "Account no." },
  { key: "ifsc", type: "string", required: false, choices: null, about: "IFSC" },
  { key: "branch", type: "string", required: false, choices: null, about: "Branch" },
  { key: "is_main", type: "boolean", required: false, choices: null, about: "Main account" },
];

/** A party's bank accounts: listed and added through /masters/party/{id}/bank-accounts with a save key (REQ-192). */
export default function PartyBanks() {
  const { id, name } = useLocalSearchParams<{ id: string; name?: string }>();
  const insets = useSafeAreaInsets();
  const head = useHeadHeight();
  const { colors } = useTheme();
  const online = useOnline();
  const [banks, again] = useLoad<{ accounts: Account[] }>(`/masters/party/${id}/bank-accounts`);
  const key = useRef(freshKey());
  const [values, setValues] = useState<Record<string, unknown>>({});
  const [lines, setLines] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);

  // Double-tap guard (REQ-217): a second tap while the first is still sending does nothing.
  const sending = useRef(false);
  const save = () => {
    if (sending.current) return;
    sending.current = true;
    void saveOnce().finally(() => (sending.current = false));
  };
  const saveOnce = async () => {
    if (busy || !online) return;
    setBusy(true);
    setLines([]);
    const body = Object.fromEntries(Object.entries(values).filter(([, v]) => v !== "" && v !== null && v !== undefined));
    const a = await sendChange<Saved>(`/masters/party/${id}/bank-accounts`, { values: body }, key.current);
    setBusy(false);
    if (a.kind === "gone") return;
    if (a.kind === "quiet") return setLines(["Thodi der me dobara"]);
    if (a.kind === "line") return setLines([lineOf(a)]);
    if (!a.data.ok) return setLines(a.data.errors ?? []);
    toast(a.data.message ?? "");
    key.current = freshKey();
    setValues({});
    again();
  };

  return (
    <Frame testID="party-banks" title="Bank accounts" sub={name} back fixed>
      <KeyboardAwareScrollView bottomOffset={96} contentContainerStyle={{ paddingTop: head + space.md, paddingBottom: insets.bottom + space.xxl, paddingHorizontal: space.lg, gap: space.md }}>
        {banks.kind === "loading" ? <ActivityIndicator color={colors.teal} /> : null}
        {banks.kind === "line" || banks.kind === "refused" ? <Problem testID="party-banks-error" line={banks.line} onAgain={again} /> : null}
        {banks.kind === "ok" && banks.data.accounts.length === 0 ? (
          <Txt v="label" muted testID="party-banks-none">
            Koi bank account nahi
          </Txt>
        ) : null}
        {banks.kind === "ok"
          ? banks.data.accounts.map((b, i) => (
              <GlassCard key={b.id ?? i} testID={`party-bank-${i}`} style={s.card}>
                <Landmark size={18} color={colors.teal} />
                <View style={s.grow}>
                  <Txt v="label">{`${b.bank_name ?? ""} · ${b.account_no ?? ""}`}</Txt>
                  <Txt v="caption" muted>
                    {[b.banking_name, b.ifsc, b.branch].filter(Boolean).join(" · ")}
                  </Txt>
                </View>
                {b.is_main ? (
                  <Txt v="caption" color={colors.teal}>
                    Main
                  </Txt>
                ) : null}
              </GlassCard>
            ))
          : null}
        <Txt v="micro" muted style={s.top}>
          Naya account
        </Txt>
        <GlassCard style={s.form}>
          {FIELDS.map((f) => (
            <MasterField key={f.key} master="party" field={f} value={values[f.key]} names={{}} errors={[]} onChange={(v) => setValues((was) => ({ ...was, [f.key]: v }))} />
          ))}
        </GlassCard>
        {lines.length ? (
          <View testID="party-banks-lines" style={[s.lines, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
            {lines.map((l) => (
              <Txt key={l} v="label" color={colors.roseInk}>
                {l}
              </Txt>
            ))}
          </View>
        ) : null}
        {!online ? (
          <Txt v="label" color={colors.roseInk} testID="party-banks-offline">
            Internet nahi hai
          </Txt>
        ) : null}
        <Press testID="party-banks-save" onPress={!online || busy ? undefined : () => void save()} style={[s.save, { backgroundColor: online ? colors.brandPrimary : colors.border }]}>
          {busy ? <ActivityIndicator color={colors.onBrandPrimary} /> : <Save size={18} color={colors.onBrandPrimary} />}
          <Txt v="card" color={colors.onBrandPrimary}>
            Save
          </Txt>
        </Press>
      </KeyboardAwareScrollView>
    </Frame>
  );
}

const s = StyleSheet.create({
  card: { padding: space.lg, flexDirection: "row", alignItems: "center", gap: space.md },
  grow: { flex: 1, gap: 2 },
  top: { paddingTop: space.md },
  form: { padding: space.lg, gap: space.lg },
  lines: { borderRadius: radius.md, borderWidth: 1, padding: space.md, gap: 4 },
  save: { height: 54, borderRadius: 27, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.sm },
});
