import { useLocalSearchParams, useNavigation, useRouter, usePreventRemove } from "expo-router";
import { ListChecks, Save } from "@/src/icons";
import { useState } from "react";
import { ActivityIndicator, StyleSheet, View } from "react-native";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { useOnline } from "@/src/checking/online";
import { CreateField } from "@/src/create/CreateField";
import { Leave } from "@/src/create/Leave";
import { Lines } from "@/src/create/Lines";
import { type CForm, type Option, filled, shownIf } from "@/src/create/model";
import { Errors, Preview, SavedCard } from "@/src/create/Result";
import { useCreate } from "@/src/create/useCreate";
import { useLoad } from "@/src/shell";
import { gutter, radius, space, useTheme } from "@/src/theme";
import { Frame, useHeadHeight } from "@/src/ui/Frame";
import { GlassCard } from "@/src/ui/Glass";
import { LiquidFill } from "@/src/ui/Liquid";
import { Press } from "@/src/ui/Press";
import { Problem } from "@/src/ui/Problem";
import { Bone } from "@/src/ui/Shimmer";
import { Txt } from "@/src/ui/Txt";

/** Phase 63 (parked in Phase 64, REQ-943: no route imports this): one Create form for every type, drawn only from `GET /create/{type}` (REQ-902). */
export default function CreateScreen() {
  const { type } = useLocalSearchParams<{ type: string }>();
  const [form, again] = useLoad<CForm>(`/create/${type}`);
  if (form.kind === "ok") return <FormBody form={form.data} />;
  return (
    <Frame testID="create" title="Nayi entry" back>
      {form.kind === "loading" ? <Bone style={s.bone} /> : null}
      {form.kind === "line" ? <Problem testID="create-error" line={form.line} onAgain={again} /> : null}
      {form.kind === "refused" ? <Problem testID="create-error" line={form.line} /> : null}
    </Frame>
  );
}

function FormBody({ form }: { form: CForm }) {
  const c = useCreate(form);
  const insets = useSafeAreaInsets();
  const head = useHeadHeight();
  const router = useRouter();
  const nav = useNavigation();
  const [leaving, setLeaving] = useState<null | (() => void)>(null);
  const [gone, setGone] = useState(false);
  // "Form chhod dein?" when something is typed and not yet saved (REQ-923); "Chhodo" lifts the guard, then leaves
  usePreventRemove(filled(form.fields, c.values) && !c.done.saved && !c.done.busy && !gone, ({ data }) =>
    setLeaving(() => () => {
      setGone(true);
      setTimeout(() => nav.dispatch(data.action), 0);
    }),
  );
  const errors = [...(c.check.answer && !c.check.answer.ok ? (c.check.answer.errors ?? []) : []), ...(c.check.line ? [c.check.line] : []), ...(c.done.refused?.errors ?? []), ...(c.done.line ? [c.done.line] : [])];
  const open = () => c.done.saved?.entry && router.push({ pathname: "/entry", params: { path: `/entries/${c.done.saved.entry.module}/${c.done.saved.entry.id}`, title: c.done.saved.entry.number } });
  return (
    <Frame testID="create" title={form.name} sub={form.about} back fixed>
      <KeyboardAwareScrollView bottomOffset={110} keyboardShouldPersistTaps="handled" contentContainerStyle={{ paddingTop: head + space.md, paddingBottom: insets.bottom + space.xxl, paddingHorizontal: gutter, gap: space.md }}>
        {c.done.saved ? <SavedCard saved={c.done.saved} onOpen={open} onAgain={c.again} /> : null}
        {!c.done.saved ? <Boxes form={form} c={c} /> : null}
        <Errors lines={errors} testID="create-errors" />
        {c.check.answer && c.fresh ? <Preview answer={c.check.answer} onConfirm={c.confirm} /> : null}
        {c.check.answer && !c.check.answer.ok && c.check.sig ? <Preview answer={{ ...c.check.answer, preview: [] }} onConfirm={c.confirm} /> : null}
        {!c.done.saved ? <Actions c={c} /> : null}
      </KeyboardAwareScrollView>
      {leaving ? <Leave onStay={() => setLeaving(null)} onLeave={leaving} /> : null}
    </Frame>
  );
}

type C = ReturnType<typeof useCreate>;

/** The boxes in the website's order; hidden ones (`when`) are not drawn and not sent (REQ-904, REQ-905). */
function Boxes({ form, c }: { form: CForm; c: C }) {
  return (
    <GlassCard testID="create-card" style={s.card}>
      {form.fields.filter((f) => shownIf(f, c.values)).map((f) => {
        const p = { form: form.key, field: f, value: c.values[f.key], values: c.values, names: c.names, test: `create-field-${f.key}`, onChange: (v: unknown, picked?: Option[]) => c.set(f.key, v, picked) };
        return f.kind === "lines" ? <Lines key={f.key} {...p} /> : <CreateField key={f.key} {...p} />;
      })}
    </GlassCard>
  );
}

/** Jaanch, then Save — Save only after an `ok` Jaanch of these exact values (REQ-910, REQ-911); one tap only. */
function Actions({ c }: { c: C }) {
  const { colors } = useTheme();
  const online = useOnline();
  const canSave = c.fresh && online && !c.done.busy;
  return (
    <View style={s.actions}>
      <Press squish testID="create-jaanch" label="Jaanch" onPress={c.check.busy ? undefined : c.jaanch} style={[s.btn, s.half, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim }]}>
        {c.check.busy ? <ActivityIndicator color={colors.onSurface} /> : <ListChecks size={18} color={colors.onSurface} />}
        <Txt v="card">Jaanch</Txt>
      </Press>
      <Press squish testID="create-save" label="Save" state={{ disabled: !canSave }} onPress={canSave ? c.save : undefined} style={[s.btn, s.half, { backgroundColor: colors.border, borderColor: colors.rim, opacity: canSave || c.done.busy ? 1 : 0.45 }]}>
        {canSave ? <LiquidFill round={27} /> : null}
        {c.done.busy ? <ActivityIndicator color={colors.ink} /> : <Save size={18} color={colors.ink} />}
        <Txt v="card" color={colors.ink}>
          {c.done.busy ? "Save ho raha hai..." : c.done.unsent ? "Dobara bhejo" : "Save"}
        </Txt>
      </Press>
      {!online ? (
        <Txt v="label" color={colors.roseInk} testID="create-offline">
          Internet nahi hai
        </Txt>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  bone: { height: 320, borderRadius: radius.lg },
  card: { padding: space.lg, gap: space.lg },
  actions: { flexDirection: "row", flexWrap: "wrap", gap: space.md },
  btn: { height: 54, borderRadius: 27, borderWidth: 1, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.sm, overflow: "hidden" },
  half: { flexGrow: 1, flexBasis: "40%" },
});
