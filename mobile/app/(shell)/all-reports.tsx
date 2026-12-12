import { FlashList } from "@shopify/flash-list";
import { useRouter } from "expo-router";
import { StyleSheet, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import type { Catalog } from "@/src/pipeline";
import type { Params } from "@/src/report/types";
import { useShell } from "@/src/shell";
import { space, useTheme } from "@/src/theme";
import { Frame, useHeadHeight } from "@/src/ui/Frame";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

type Row = { kind: "head"; key: string; name: string } | { kind: "line"; key: string; id: string | null; name: string; query?: Params };

function rows(catalog: Catalog): Row[] {
  const home = catalog.home.flatMap((g): Row[] => [
    { kind: "head", key: `home-${g.key}`, name: g.name },
    ...g.reports
      .filter((r) => r.available)
      .flatMap((r): Row[] => [
        { kind: "line", key: `home-${r.n}`, id: r.report, name: `${r.n}. ${r.name}`, query: r.query },
        ...r.also.map((a, i): Row => ({ kind: "line", key: `home-${r.n}-also-${i}`, id: r.report, name: a.name, query: a.query })),
      ]),
  ]);
  const more = catalog.more.flatMap((g): Row[] => [
    { kind: "head", key: `more-${g.key}`, name: g.name },
    ...g.reports.map((r): Row => ({ kind: "line", key: `more-${g.key}-${r.id}`, id: r.id, name: r.name })),
  ]);
  return [...home, ...more];
}

export default function AllReports() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const head = useHeadHeight();
  const { colors } = useTheme();
  const { catalog } = useShell();
  const data = catalog.kind === "ok" ? rows(catalog.data) : [];
  return (
    <Frame testID="all-reports" title="All reports" back fixed>
      <FlashList
        data={data}
        keyExtractor={(r) => r.key}
        getItemType={(r) => r.kind}
        contentContainerStyle={{ paddingTop: head + space.sm, paddingBottom: insets.bottom + space.xl, paddingHorizontal: space.lg }}
        renderItem={({ item }) =>
          item.kind === "head" ? (
            <Txt v="micro" muted style={s.head} testID={`all-reports-${item.key}`}>
              {item.name}
            </Txt>
          ) : (
            <Press
              testID={`all-reports-line-${item.key}`}
              onPress={() =>
                item.id ? router.push({ pathname: "/report/[id]", params: { id: item.id, p: JSON.stringify(item.query ?? {}) } }) : router.navigate("/checking")
              }
              style={[s.line, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim }]}
            >
              <Txt v="label">{item.name}</Txt>
            </Press>
          )
        }
        ItemSeparatorComponent={() => <View style={s.sep} />}
      />
    </Frame>
  );
}

const s = StyleSheet.create({
  head: { paddingTop: space.lg, paddingBottom: space.xs },
  line: { minHeight: 48, paddingHorizontal: space.lg, justifyContent: "center", borderRadius: 14, borderWidth: 1 },
  sep: { height: space.sm },
});
