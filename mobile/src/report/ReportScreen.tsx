import { type ReactNode, useContext, useEffect, useMemo, useRef } from "react";
import { StyleSheet, View } from "react-native";

import { specIndex } from "@/src/content";
import { periodLine } from "@/src/format";
import { Empty } from "@/src/ui/Empty";
import { call } from "@/src/door";
import { FilterPanel } from "@/src/filters/FilterPanel";
import { changedCount, eitherLine, eitherMet, shownFilters } from "@/src/filters/model";
import { DrillProvider, ListedProvider, useMakeDrill } from "@/src/report/drill";
import { clearWith, ReportBody, rememberShape, shapeOf, Skeleton } from "@/src/report/ReportBody";
import type { Filter, Params, ReportAnswer } from "@/src/report/types";
import { query, useReport } from "@/src/report/useReport";
import { useShell } from "@/src/shell";
import { space, useTheme, gutter } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Flying } from "@/src/ui/Morph";
import { hideOverlay, showOverlay } from "@/src/ui/Overlay";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

type Props = {
  id: string;
  params: Params;
  /** The params this level was opened with (a drill's open.params); the badge counts changes from these. */
  opened?: Params;
  depth: number;
  onParams: (p: Params) => void;
  onTitle?: (title: string, period: string) => void;
  header?: ReactNode;
  embedded?: boolean;
  top: number;
  bottom: number;
};

/** The row a refusal like "Select a party type or up to 200 parties…" points at: the report's own party rows, nothing invented. */
const partyRow = (filters: Filter[]) => shownFilters(filters).find((f) => f.list === "party-types" || f.list === "parties")?.key;

export function ReportScreen(props: Props) {
  const { catalog } = useShell();
  const index = useMemo(() => (catalog.kind === "ok" ? specIndex(catalog.data) : null), [catalog]);
  const listed = useMemo(() => (id: string) => !index || index.has(id), [index]);
  const spec = index?.get(props.id);
  const filters = spec?.filters ?? [];
  const missing = filters.filter((f) => f.required && (props.params[f.key] === undefined || props.params[f.key] === ""));
  const either = spec?.either ?? [];
  const drill = useMakeDrill(props.depth, listed);
  // F-57-1 (D-33, REQ-570): an address the catalog does not list (a report the website has not given this phone yet,
  // reached by a link) asks nothing and draws nothing; it opens by itself the day the catalog lists it
  // F-57-2: while the catalog is still on its way (a cold start on a report address), ask nothing yet: without the
  // catalog the app cannot know the report's gate (`required` / `either`) and would ask it bare (400)
  if (catalog.kind === "loading")
    return (
      <View style={[s.wrap, { paddingTop: props.top }]}>
        {props.header}
        <Skeleton shape={shapeOf(props.id)} />
      </View>
    );
  if (catalog.kind === "ok" && !spec)
    return (
      <View style={[s.wrap, { paddingTop: props.top }]}>
        {props.header}
        <Empty testID="report-not-listed" line="Yeh report abhi aapki list me nahi hai" fix="Website ki list me aate hi yahin khulegi." />
      </View>
    );
  return (
    <DrillProvider value={drill}>
      <ListedProvider value={listed}>
        {missing.length > 0 ? (
          <Gate {...props} filters={filters} need={missing[0]} />
        ) : !eitherMet(either, props.params) ? (
          <EitherGate {...props} filters={filters} either={either} />
        ) : (
          <Loaded key={props.id} {...props} filters={filters} files={spec?.files ?? []} either={either} />
        )}
      </ListedProvider>
    </DrillProvider>
  );
}

function usePanel(filters: Filter[], params: Params, either?: { line: string; keys: string[] }) {
  const { version } = useShell();
  const today = version.kind === "ok" ? version.data.server_day : undefined;
  return (focus: string | undefined, applied: ReportAnswer["applied"] | undefined, onApply: (next: Params) => Promise<string | null>) =>
    showOverlay(<FilterPanel filters={filters} params={params} applied={applied} focus={focus} today={today} onApply={onApply} onClose={hideOverlay} either={either} />);
}

/** D-48 (5.4 §3): the report is not asked until one of its `either` filters is set; its filter panel opens first with the line. */
function EitherGate({ params, onParams, header, top, filters, either }: Props & { filters: Filter[]; either: string[] }) {
  const { colors } = useTheme();
  const ask = eitherLine(either, filters);
  const panel = usePanel(filters, params, { line: ask, keys: either });
  const pick = () =>
    panel(either[0], undefined, async (next) => {
      hideOverlay();
      onParams(next);
      return null;
    });
  const opened = useRef(false);
  useEffect(() => {
    // F-57-4: after this commit, so the overlay host's "new screen → close layers" (same commit) does not close it again
    // (a real tap from Home / a story opened the gate card but not the panel)
    const t = setTimeout(() => {
      if (opened.current) return;
      opened.current = true;
      pick();
    }, 0);
    return () => clearTimeout(t);
    // opened once, on arrival
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return (
    <View style={[s.wrap, { paddingTop: top }]}>
      {header}
      <GlassCard testID="either-gate" style={s.card}>
        <Txt v="label" testID="either-gate-line">
          {ask}
        </Txt>
        <Press testID="either-gate-pick" onPress={pick} style={[s.button, { backgroundColor: colors.bubble, borderColor: colors.bubbleRim, boxShadow: `0 0 14px ${colors.bubbleGlow}` }]}>
          <Txt v="label">Filters</Txt>
        </Press>
      </GlassCard>
    </View>
  );
}

function Loaded({ id, params, opened, depth, header, embedded, top, bottom, files, filters, onTitle, onParams, either }: Props & { files: string[]; filters: Filter[]; either: string[] }) {
  // the request leaves here, on mount, exactly as before; only the drawing of the body waits for the flight
  const report = useReport(id, params);
  // Phase 60 pocket 1: while the tile's title flies into the title bar, only the skeleton draws; the body after it lands
  const flying = useContext(Flying);
  const answer = report.state.kind === "ok" ? report.state.answer : null;
  const panel = usePanel(filters, params);
  useEffect(() => {
    if (answer) rememberShape(id, answer); // Phase 69 REQ-1044: the skeleton takes this shape next time
    if (answer && onTitle) onTitle(answer.title || answer.report.name, periodLine(answer.applied.period));
  }, [answer, onTitle, id]);
  /** Reads the report with the new filters first; only a good answer replaces the shown one (REQ-140). */
  const tryFilters = async (next: Params): Promise<string | null> => {
    const ask = query({ ...next, ...(report.q ? { q: report.q } : {}) });
    const a = await call<ReportAnswer>(`/reports/${id}${ask ? `?${ask}` : ""}`);
    if (a.kind === "line") return a.line;
    if (a.kind === "quiet") return "Thodi der me dobara";
    if (a.kind === "ok") {
      report.prime(next, a.data);
      onParams(next);
    }
    hideOverlay();
    return null;
  };
  const shown = shownFilters(filters).length > 0;
  if (flying)
    return (
      <View style={[s.wrap, { paddingTop: top }]}>
        {header}
        <Skeleton shape={shapeOf(id)} />
      </View>
    );
  return (
    <ReportBody
      key={id}
      id={id}
      params={params}
      depth={depth}
      files={files}
      report={report}
      header={header}
      embedded={embedded}
      top={top}
      bottom={bottom}
      filters={{ shown, searchable: filters.some((f) => f.key === "q"), count: changedCount(filters, params, opened), refusedAt: partyRow(filters), open: (focus) => panel(focus, answer?.applied, tryFilters), clear: (key) => clearWith(filters, params, either, key, tryFilters) }}
    />
  );
}

function Gate({ params, onParams, header, need, top, filters }: Props & { need: Filter; filters: Filter[] }) {
  const { colors } = useTheme();
  const panel = usePanel(filters, params);
  const pick = () =>
    panel(need.key, undefined, async (next) => {
      hideOverlay();
      onParams(next);
      return null;
    });
  return (
    <View style={[s.wrap, { paddingTop: top }]}>
      {header}
      <GlassCard testID="required-gate" style={s.card}>
        {need.about ? (
          <Txt v="small" muted>
            {need.about}
          </Txt>
        ) : null}
        <Press testID="required-gate-pick" onPress={pick} style={[s.button, { backgroundColor: colors.bubble, borderColor: colors.bubbleRim, boxShadow: `0 0 14px ${colors.bubbleGlow}` }]}>
          <Txt v="label">{`Select ${need.label}`}</Txt>
        </Press>
      </GlassCard>
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { paddingHorizontal: gutter, gap: space.md },
  card: { padding: space.lg, gap: space.md },
  button: { height: 44, paddingHorizontal: space.xl, borderRadius: 22, justifyContent: "center", alignItems: "center", borderWidth: 1, alignSelf: "flex-start" },
});
