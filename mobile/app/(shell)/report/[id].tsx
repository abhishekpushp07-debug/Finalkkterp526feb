import { useLocalSearchParams } from "expo-router";
import { useCallback, useState } from "react";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { reportIndex } from "@/src/content";
import { keepFilters, recallFilters } from "@/src/filters/model";
import { ReportScreen } from "@/src/report/ReportScreen";
import type { Params } from "@/src/report/types";
import { useShell } from "@/src/shell";
import { space } from "@/src/theme";
import { Frame, useHeadHeight } from "@/src/ui/Frame";

export default function ReportRoute() {
  const { id, p, d } = useLocalSearchParams<{ id: string; p?: string; d?: string }>();
  const insets = useSafeAreaInsets();
  const head = useHeadHeight();
  const { catalog } = useShell();
  // The params this report was opened with (open.params as given); filters chosen here are kept while the app is open.
  const [memory] = useState(() => `${id}|${d ?? "0"}|${p ?? ""}`);
  const [opened] = useState<Params>(() => (p ? (JSON.parse(p) as Params) : {}));
  const [params, setParams] = useState<Params>(() => recallFilters(memory) ?? opened);
  const [title, setTitle] = useState<{ title: string; period: string } | null>(null);
  const onTitle = useCallback((t: string, period: string) => setTitle({ title: t, period }), []);
  const onParams = useCallback(
    (next: Params) => {
      keepFilters(memory, next);
      setParams(next);
    },
    [memory],
  );
  const name = catalog.kind === "ok" ? reportIndex(catalog.data).get(id)?.name : undefined;
  return (
    <Frame testID="report" title={title?.title ?? name ?? id} sub={title?.period} back fixed>
      <ReportScreen id={id} params={params} opened={opened} depth={Number(d ?? 0)} onParams={onParams} onTitle={onTitle} top={head + space.md} bottom={insets.bottom + space.xxl} />
    </Frame>
  );
}
