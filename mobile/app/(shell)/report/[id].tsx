import { useLocalSearchParams } from "expo-router";
import { lazy, Suspense, useCallback, useState } from "react";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { specIndex, viewsOf } from "@/src/content";
import { keepFilters, recallFilters } from "@/src/filters/model";
import { Dikhao } from "@/src/report/Dikhao";
import { FilesPill } from "@/src/report/FilesPill";
import { linkParams } from "@/src/report/linkParams";
import { PinToggle } from "@/src/report/PinToggle";
import type { Params } from "@/src/report/types";
import { carry } from "@/src/report/views";
import { useShell } from "@/src/shell";
import { space } from "@/src/theme";
import { Frame, useHeadHeight } from "@/src/ui/Frame";

/** The "दिखाओ" view chosen per opened report, kept while the app is open (like the filters). */
const chosen = new Map<string, string>();
// Phase 83 REQ-1323: the report renderers load when a report first opens, not at app start (web: their own file)
const ReportScreen = lazy(() => import("@/src/report/ReportScreen").then((m) => ({ default: m.ReportScreen })));

export default function ReportRoute() {
  const { id, p, d } = useLocalSearchParams<{ id: string; p?: string; d?: string }>();
  const insets = useSafeAreaInsets();
  const head = useHeadHeight();
  const { catalog } = useShell();
  // The params this report was opened with (open.params as given); filters chosen here are kept while the app is open.
  const [memory] = useState(() => `${id}|${d ?? "0"}|${p ?? ""}`);
  const [opened] = useState<Params>(() => linkParams(p));
  const index = catalog.kind === "ok" ? specIndex(catalog.data) : null;
  const views = viewsOf(index?.get(id));
  // D-30: a chosen view replaces the report in place (no new Back step); the opened report is always the first chip
  const [view, setView] = useState(() => (views.length ? (chosen.get(memory) ?? id) : id));
  const at = view === id ? memory : `${memory}|${view}`;
  const [params, setParams] = useState<Params>(() => recallFilters(at) ?? (view === id ? opened : {}));
  const [title, setTitle] = useState<{ title: string; period: string } | null>(null);
  const onTitle = useCallback((t: string, period: string) => setTitle({ title: t, period }), []);
  const onParams = useCallback((next: Params) => (keepFilters(at, next), setParams(next)), [at]);
  const choose = (next: string) => {
    if (next === view || !index) return;
    // D-31: same-key filter values go along; the rest take the new view's defaults
    const moved = carry(index.get(view), index.get(next), params);
    chosen.set(memory, next);
    keepFilters(next === id ? memory : `${memory}|${next}`, moved);
    setTitle(null);
    setParams(moved);
    setView(next);
  };
  const base = index?.get(id);
  const name = index?.get(view)?.name;
  const header = base && views.length ? <Dikhao report={base} views={views} value={view} onChange={choose} /> : undefined;
  return (
    <Frame testID="report" title={title?.title ?? name ?? id} sub={title?.period} back fixed right={
        <View style={s.right}>
          {Number(d ?? 0) === 0 ? <PinToggle id={view} /> : null}
          <FilesPill key={view} id={view} params={params} files={index?.get(view)?.files ?? []} />
        </View>
      }>
      <Suspense fallback={null}><ReportScreen key={view} id={view} params={params} opened={view === id ? opened : {}} depth={Number(d ?? 0)} onParams={onParams} onTitle={onTitle} header={header} top={head + space.md} bottom={insets.bottom + space.xxl} /></Suspense>
    </Frame>
  );
}

const s = StyleSheet.create({ right: { flexDirection: "row", alignItems: "center", gap: space.sm, flexShrink: 0 } });
