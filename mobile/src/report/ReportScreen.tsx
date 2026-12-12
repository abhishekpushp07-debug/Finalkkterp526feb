import { type ReactNode, useEffect, useMemo, useState } from "react";
import { StyleSheet, TextInput, View } from "react-native";

import { Picker } from "@/src/Picker";
import { reportIndex } from "@/src/content";
import { DrillProvider, useMakeDrill } from "@/src/report/drill";
import { ReportBody } from "@/src/report/ReportBody";
import type { Filter, Params } from "@/src/report/types";
import { useReport } from "@/src/report/useReport";
import { useShell } from "@/src/shell";
import { font, radius, space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { hideOverlay, showOverlay } from "@/src/ui/Overlay";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

type Props = {
  id: string;
  params: Params;
  depth: number;
  onParams: (p: Params) => void;
  onTitle?: (title: string, period: string) => void;
  header?: ReactNode;
  embedded?: boolean;
  top: number;
  bottom: number;
};

export function ReportScreen(props: Props) {
  const { catalog } = useShell();
  const spec = catalog.kind === "ok" ? reportIndex(catalog.data).get(props.id) : undefined;
  const missing = (spec?.filters ?? []).filter((f) => f.required && (props.params[f.key] === undefined || props.params[f.key] === ""));
  const drill = useMakeDrill(props.depth);
  return (
    <DrillProvider value={drill}>
      {missing.length > 0 ? <Gate {...props} need={missing[0]} /> : <Loaded key={props.id} {...props} files={spec?.files ?? []} />}
    </DrillProvider>
  );
}

function Loaded({ id, params, depth, header, embedded, top, bottom, files, onTitle }: Props & { files: string[] }) {
  const report = useReport(id, params);
  const answer = report.state.kind === "ok" ? report.state.answer : null;
  useEffect(() => {
    if (answer && onTitle) onTitle(answer.title || answer.report.name, answer.applied.period?.text ?? "");
  }, [answer, onTitle]);
  return <ReportBody key={id} id={id} params={params} depth={depth} files={files} report={report} header={header} embedded={embedded} top={top} bottom={bottom} />;
}

function Gate({ params, onParams, header, need, top }: Props & { need: Filter }) {
  const { colors, tone } = useTheme();
  const { version } = useShell();
  const [typed, setTyped] = useState(version.kind === "ok" ? version.data.server_day : "");
  const pick = () =>
    showOverlay(
      <Picker
        testID="filter-picker"
        title={`Select ${need.label}`}
        list={need.list}
        onClose={hideOverlay}
        onPick={(c) => {
          hideOverlay();
          onParams({ ...params, [need.key]: c.id });
        }}
      />,
    );
  const box = useMemo(() => [s.date, { color: colors.onSurface, backgroundColor: colors.surfaceTertiary, borderColor: colors.rim, fontFamily: font("Regular") }], [colors]);
  return (
    <View style={[s.wrap, { paddingTop: top }]}>
      {header}
      <GlassCard testID="required-gate" style={s.card}>
        {need.about ? (
          <Txt v="small" muted>
            {need.about}
          </Txt>
        ) : null}
        {need.kind === "date" ? (
          <View style={s.row}>
            <TextInput testID="required-gate-date" value={typed} onChangeText={setTyped} placeholder="YYYY-MM-DD" placeholderTextColor={colors.muted} style={box} />
            <Press testID="required-gate-open" onPress={() => onParams({ ...params, [need.key]: typed.trim() })} style={[s.button, { backgroundColor: tone.teal }]}>
              <Txt v="label" color={colors.onBrand}>
                Open
              </Txt>
            </Press>
          </View>
        ) : (
          <Press testID="required-gate-pick" onPress={pick} style={[s.button, s.pick, { backgroundColor: colors.bubble, borderColor: colors.bubbleRim, boxShadow: `0 0 14px ${colors.bubbleGlow}` }]}>
            <Txt v="label">{`Select ${need.label}`}</Txt>
          </Press>
        )}
      </GlassCard>
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { paddingHorizontal: space.lg, gap: space.md },
  card: { padding: space.lg, gap: space.md },
  row: { flexDirection: "row", gap: space.sm },
  date: { flex: 1, height: 44, borderRadius: radius.pill, borderWidth: 1, paddingHorizontal: space.lg, fontSize: 15 },
  button: { height: 44, paddingHorizontal: space.xl, borderRadius: radius.pill, justifyContent: "center", alignItems: "center" },
  pick: { borderWidth: 1, alignSelf: "flex-start" },
});
