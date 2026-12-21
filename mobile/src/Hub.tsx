import { lazy, Suspense, useState } from "react";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { specIndex } from "@/src/content";
import { keepFilters, recallFilters } from "@/src/filters/model";
import type { Params } from "@/src/report/types";
import { useShell } from "@/src/shell";
import { space, gutter } from "@/src/theme";
import { BAR_HEIGHT } from "@/src/ui/BottomBar";
import { LiquidTabs } from "@/src/ui/Bubble";
import { Frame, useHeadHeight } from "@/src/ui/Frame";
import { Problem } from "@/src/ui/Problem";

type Props = { title: string; testID: string; tabs: { key: string; label: string }[] };

const kept = new Map<string, string>();
const memory = (tab: string, report: string) => `hub|${tab}|${report}`;

// Phase 83 REQ-1323: the report renderers load with the first report shown (as on the report screen)
const ReportScreen = lazy(() => import("@/src/report/ReportScreen").then((m) => ({ default: m.ReportScreen })));

export function Hub({ title, testID, tabs }: Props) {
  const insets = useSafeAreaInsets();
  const head = useHeadHeight(true);
  const { catalog, reload } = useShell();
  // Phase 77: a tab may be a दिखाओ view shown alone (Payment → Outstanding Receivables is now a view of Outstanding Payables)
  const index = catalog.kind === "ok" ? specIndex(catalog.data) : null;
  const shown = tabs.filter((t) => index?.has(t.key));
  const [pick, setPick] = useState<string | null>(kept.get(testID) ?? null);
  const [params, setParams] = useState<Record<string, Params>>({});
  const value = shown.some((t) => t.key === pick) ? (pick as string) : (shown[0]?.key ?? "");
  const choose = (key: string) => {
    kept.set(testID, key);
    setPick(key);
  };
  const onParams = (next: Params) => {
    keepFilters(memory(testID, value), next);
    setParams((all) => ({ ...all, [value]: next }));
  };
  return (
    <Frame testID={testID} title={title} fixed compact below={<LiquidTabs testPrefix={`${testID}-tab`} items={shown} value={value} onChange={choose} />}>
      {catalog.kind === "line" || catalog.kind === "refused" ? (
        <View style={[s.pad, { paddingTop: head + space.md }]}>
          <Problem testID={`${testID}-error`} line={catalog.line} onAgain={reload} />
        </View>
      ) : null}
      {catalog.kind === "ok" && !value ? (
        <View style={[s.pad, { paddingTop: head + space.md }]}>
          <Problem testID={`${testID}-none`} line="This report is not in your access." />
        </View>
      ) : null}
      {value ? (
        <Suspense fallback={null}>
          <ReportScreen key={value} id={value} params={params[value] ?? recallFilters(memory(testID, value)) ?? EMPTY} depth={0} onParams={onParams} embedded top={head + 56 + space.sm} bottom={BAR_HEIGHT + insets.bottom + space.xl} />
        </Suspense>
      ) : null}
    </Frame>
  );
}

const EMPTY: Params = {};

const s = StyleSheet.create({
  pad: { paddingHorizontal: gutter },
});
