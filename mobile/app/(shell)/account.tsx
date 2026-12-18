import { useState } from "react";
import { ActivityIndicator, StyleSheet, View } from "react-native";

import { type Ask, askClose, cancelClose, type CloseState, decide, requestsOf, WORDS } from "@/src/account/close";
import { PinForm } from "@/src/account/PinForm";
import { day, indiaTime } from "@/src/format";
import { useLoad, useShell } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { Frame } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { Problem } from "@/src/ui/Problem";
import { SectionLabel } from "@/src/ui/SectionLabel";
import { Txt } from "@/src/ui/Txt";

/** D-52 (5.4 §6, Play Store): Settings → "Account band karo". Everything is the website's: nothing is closed by the app itself. */
export default function Account() {
  const { colors } = useTheme();
  const { reversion } = useShell();
  const [got, again] = useLoad<CloseState>("/account/close");
  const data = got.kind === "ok" ? got.data : null;
  const after = () => {
    again();
    reversion();
  };
  return (
    <Frame testID="account" title="Account band karo" back>
      {got.kind === "loading" ? <ActivityIndicator color={colors.teal} testID="account-loading" /> : null}
      {got.kind === "line" ? <Problem testID="account-error" line={got.line} onAgain={again} /> : null}
      {got.kind === "refused" ? <Problem testID="account-error" line={got.line} /> : null}
      {data && !data.owner ? <StaffClose data={data} after={after} /> : null}
      {data?.owner ? <OwnerClose data={data} after={after} /> : null}
      {data?.owner ? <StaffRequests /> : null}
    </Frame>
  );
}

function Cancel({ testID, after }: { testID: string; after: () => void }) {
  const { colors } = useTheme();
  const [busy, setBusy] = useState(false);
  const [line, setLine] = useState<string | null>(null);
  const go = async () => {
    setBusy(true);
    const refused = await cancelClose();
    setBusy(false);
    setLine(refused);
    if (!refused) after();
  };
  return (
    <View style={s.gap}>
      <Press testID={testID} onPress={busy ? undefined : () => void go()} state={{ disabled: busy }} style={[s.button, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
        {busy ? <ActivityIndicator color={colors.teal} /> : null}
        <Txt v="card">Cancel</Txt>
      </Press>
      {line ? (
        <Txt v="label" color={colors.roseInk} testID={`${testID}-line`}>
          {line}
        </Txt>
      ) : null}
    </View>
  );
}

const when = (a: Ask) => (a.asked_at ? indiaTime(a.asked_at) : "");

function StaffClose({ data, after }: { data: CloseState; after: () => void }) {
  const ask = data.ask;
  if (ask)
    return (
      <GlassCard testID="account-open" style={s.card}>
        <Txt v="card" testID="account-open-line">
          Maang bheji gayi · Owner manzoor karenge
        </Txt>
        {ask.reason ? <Txt v="small" muted>{ask.reason}</Txt> : null}
        {when(ask) ? <Txt v="caption" muted testID="account-open-at">{when(ask)}</Txt> : null}
        <Cancel testID="account-cancel" after={after} />
      </GlassCard>
    );
  return (
    <GlassCard testID="account-staff" style={s.card}>
      <Txt v="label" testID="account-staff-words">
        {WORDS.staff}
      </Txt>
      <PinForm testID="account-ask" button="Maang bhejo" reason danger onSend={async (pin, reason) => {
        const refused = await askClose(pin, reason);
        if (!refused) after();
        return refused;
      }} />
    </GlassCard>
  );
}

function OwnerClose({ data, after }: { data: CloseState; after: () => void }) {
  const { colors } = useTheme();
  const ask = data.ask;
  const closes = ask?.closes_at ?? data.company?.closes_at ?? null;
  if (ask)
    return (
      <GlassCard testID="account-open" style={s.card}>
        <Txt v="card" color={colors.roseInk} testID="account-open-line">
          {closes ? `Company ${day(closes)} ko band hogi` : "Company band karne ki maang khuli hai"}
        </Txt>
        {ask.reason ? <Txt v="small" muted>{ask.reason}</Txt> : null}
        <Cancel testID="account-cancel" after={after} />
      </GlassCard>
    );
  return (
    <GlassCard testID="account-owner" style={s.card}>
      <View testID="account-warning" style={[s.warn, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
        <Txt v="card" color={colors.roseInk}>{`${data.close_days || 30} din baad poori company band hogi`}</Txt>
        <Txt v="small" color={colors.roseInk} testID="account-owner-words">
          {WORDS.owner(data.close_days || 30)}
        </Txt>
      </View>
      <PinForm testID="account-ask" button={`${data.close_days || 30} din baad company band karo`} reason confirm={data.company?.code} danger onSend={async (pin, reason, code) => {
        const refused = await askClose(pin, reason, code);
        if (!refused) after();
        return refused;
      }} />
    </GlassCard>
  );
}

function StaffRequests() {
  const { colors } = useTheme();
  const [got, again] = useLoad<unknown>("/account/close/requests");
  const [acting, setActing] = useState<{ id: string; verdict: "approve" | "decline" } | null>(null);
  const list = got.kind === "ok" ? requestsOf(got.data) : [];
  return (
    <View style={s.gap} testID="account-requests">
      <View style={s.section}>
        <SectionLabel text="Staff ki maang" />
      </View>
      {got.kind === "loading" ? <ActivityIndicator color={colors.teal} /> : null}
      {got.kind === "line" || got.kind === "refused" ? <Problem testID="account-requests-error" line={got.line} onAgain={got.kind === "line" ? again : undefined} /> : null}
      {got.kind === "ok" && list.length === 0 ? (
        <Txt v="small" muted testID="account-requests-none">
          Koi maang nahi
        </Txt>
      ) : null}
      {list.map((r, i) => (
        <GlassCard key={r.id} testID={`account-request-${i}`} style={s.card}>
          <Txt v="card">{r.user_name ?? ""}</Txt>
          {r.reason ? <Txt v="small" muted>{r.reason}</Txt> : null}
          {when(r) ? <Txt v="caption" muted>{when(r)}</Txt> : null}
          {acting?.id === r.id && acting.verdict === "approve" ? (
            <Txt v="small" color={colors.roseInk} testID={`account-request-${i}-words`}>
              {WORDS.approve}
            </Txt>
          ) : null}
          {acting?.id === r.id ? (
            <PinForm testID={`account-request-${i}-${acting.verdict}-form`} button={acting.verdict === "approve" ? "Manzoor: account band karo" : "Mana karo"} danger={acting.verdict === "approve"} onSend={async (pin) => {
              const refused = await decide(r.id, acting.verdict, pin);
              if (!refused) {
                setActing(null);
                again();
              }
              return refused;
            }} />
          ) : (
            <View style={s.row}>
              <Press testID={`account-request-${i}-approve`} onPress={() => setActing({ id: r.id, verdict: "approve" })} style={[s.button, s.grow, { backgroundColor: colors.roseGlass, borderColor: colors.roseRim }]}>
                <Txt v="label" color={colors.roseInk}>Approve</Txt>
              </Press>
              <Press testID={`account-request-${i}-decline`} onPress={() => setActing({ id: r.id, verdict: "decline" })} style={[s.button, s.grow, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
                <Txt v="label">Decline</Txt>
              </Press>
            </View>
          )}
        </GlassCard>
      ))}
    </View>
  );
}

const s = StyleSheet.create({
  card: { padding: space.lg, gap: space.md },
  gap: { gap: space.sm },
  row: { flexDirection: "row", gap: space.sm },
  grow: { flex: 1 },
  section: { marginTop: space.md },
  warn: { borderRadius: radius.md, borderWidth: 1, padding: space.md, gap: 4 },
  button: { height: 44, paddingHorizontal: space.xl, borderRadius: radius.pill, borderWidth: 1, flexDirection: "row", gap: space.sm, alignItems: "center", justifyContent: "center" },
});
