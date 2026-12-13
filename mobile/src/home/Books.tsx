import { useRouter } from "expo-router";
import { useState } from "react";
import { ScrollView, StyleSheet, View } from "react-native";

import { OTHER_BOOKS, reportIndex } from "@/src/content";
import type { Catalog, UniversalOptions } from "@/src/pipeline";
import type { Load } from "@/src/shell";
import { radius, space, useTheme } from "@/src/theme";
import { LiquidTabs } from "@/src/ui/Bubble";
import { GlassCard } from "@/src/ui/Glass";
import { Press } from "@/src/ui/Press";
import { Problem } from "@/src/ui/Problem";
import { Txt } from "@/src/ui/Txt";

function Universal({ options }: { options: UniversalOptions }) {
  const { colors } = useTheme();
  const [book, setBook] = useState(options.books[0]?.key ?? "");
  const titles = new Map(options.chapters.map((c) => [c.key, c.title]));
  const picked = options.books.find((b) => b.key === book);
  return (
    <View style={s.gap}>
      <View style={s.bleed}>
        <LiquidTabs testPrefix="books-tab" items={options.books.map((b) => ({ key: b.key, label: b.title }))} value={book} onChange={setBook} />
      </View>
      <View testID="books-chapters" style={s.wrap}>
        {(picked?.sections ?? []).map((key) => (
          <View key={key} testID={`books-chapter-${key}`} style={[s.small, { backgroundColor: colors.surfaceSecondary, borderColor: colors.rim }]}>
            <Txt v="caption">{titles.get(key) ?? key}</Txt>
          </View>
        ))}
      </View>
    </View>
  );
}

export function Books({ catalog, options, onAgain }: { catalog: Catalog; options: Load<UniversalOptions>; onAgain: () => void }) {
  const router = useRouter();
  const { colors } = useTheme();
  const index = reportIndex(catalog);
  const others = OTHER_BOOKS.flatMap((id) => index.get(id) ?? []);
  if (options.kind === "refused" && others.length === 0) return null;
  return (
    <View style={s.gap} testID="books-section">
      <Txt v="title">Books</Txt>
      {options.kind === "ok" ? <Universal options={options.data} /> : null}
      {options.kind === "loading" ? <GlassCard style={s.skeleton} /> : null}
      {options.kind === "line" ? <Problem testID="books-error" line={options.line} onAgain={onAgain} /> : null}
      {others.length > 0 ? (
        <>
          <Txt v="micro" muted>
            Other books
          </Txt>
          <View style={s.bleed}>
            <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={s.chips}>
              {others.map((r) => (
                <Press key={r.id} slop={4} testID={`other-book-${r.id}`} onPress={() => router.push(`/report/${r.id}`)} style={[s.chip, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim, boxShadow: `0 0 12px ${colors.bubbleGlow}` }]}>
                  <Txt v="label">{r.name}</Txt>
                </Press>
              ))}
            </ScrollView>
          </View>
        </>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  gap: { gap: space.sm },
  bleed: { marginHorizontal: -space.lg },
  wrap: { flexDirection: "row", flexWrap: "wrap", gap: 6 },
  small: { height: 28, paddingHorizontal: space.md, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center" },
  skeleton: { height: 160 },
  chips: { height: 56, alignItems: "center", gap: space.sm, paddingHorizontal: space.lg },
  chip: { height: 36, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", flexShrink: 0 },
});
