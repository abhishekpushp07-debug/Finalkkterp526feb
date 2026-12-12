import { FlashList } from "@shopify/flash-list";
import { useEffect, useState } from "react";
import { ActivityIndicator, StyleSheet, TextInput, View } from "react-native";

import { type Answer, call } from "@/src/door";
import type { ListPage } from "@/src/report/types";
import { font, radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Sheet } from "@/src/ui/Sheet";
import { Txt } from "@/src/ui/Txt";

export type Choice = { id: string; name: string };

type Props = { title: string; list?: string | null; choices?: Choice[]; onPick: (choice: Choice) => void; onClose: () => void; testID: string };

type Shown = { items: Choice[]; next: string | null; line: string | null; busy: boolean; for: string };

const ask = (list: string, word: string, after: string | null) =>
  call<ListPage>(`/lists/${list}?search=${encodeURIComponent(word)}&limit=50${after ? `&after=${encodeURIComponent(after)}` : ""}`);

function apply(was: Shown, a: Answer<ListPage>, append: boolean): Shown {
  if (a.kind === "ok") return { ...was, items: append ? [...was.items, ...a.data.items] : a.data.items, next: a.data.next, line: null, busy: false };
  return { ...was, busy: false, line: a.kind === "line" ? a.line : null };
}

export function Picker({ title, list, choices, onPick, onClose, testID }: Props) {
  const { colors } = useTheme();
  const [search, setSearch] = useState("");
  const [word, setWord] = useState("");
  const [held, setShown] = useState<Shown>({ items: [], next: null, line: null, busy: false, for: "" });
  const key = `${list}|${word}`;
  const shown: Shown = held.for === key ? held : { ...held, items: [], next: null, busy: !!list };

  useEffect(() => {
    const t = setTimeout(() => setWord(search.trim()), 350);
    return () => clearTimeout(t);
  }, [search]);

  useEffect(() => {
    if (!list) return;
    let live = true;
    void ask(list, word, null).then((a) => live && setShown((x) => ({ ...apply(x, a, false), for: `${list}|${word}` })));
    return () => {
      live = false;
    };
  }, [list, word]);

  const more = () => {
    if (!list || !shown.next) return;
    setShown((x) => ({ ...x, busy: true, line: null }));
    void ask(list, word, shown.next).then((a) => setShown((x) => apply(x, a, true)));
  };

  const items = list ? shown.items : (choices ?? []).filter((c) => c.name.toLowerCase().includes(word.toLowerCase()));

  return (
    <Sheet title={title} onClose={onClose} testID={testID} tall>
      <View style={s.body}>
        <TextInput
          testID={`${testID}-search`}
          value={search}
          onChangeText={setSearch}
          placeholder="Search"
          placeholderTextColor={colors.muted}
          autoCorrect={false}
          style={[s.search, { color: colors.onSurface, backgroundColor: colors.surfaceTertiary, borderColor: colors.rim, fontFamily: font("Regular") }]}
        />
        {shown.line ? (
          <Txt v="small" testID={`${testID}-error`}>
            {shown.line}
          </Txt>
        ) : null}
        <FlashList
          data={items}
          keyExtractor={(c) => c.id}
          keyboardShouldPersistTaps="handled"
          renderItem={({ item }) => (
            <Press testID={`${testID}-item-${item.id}`} onPress={() => onPick(item)} style={[s.item, { borderBottomColor: colors.divider }]}>
              <Txt v="label">{item.name}</Txt>
            </Press>
          )}
          ListFooterComponent={
            shown.busy ? (
              <ActivityIndicator color={colors.teal} style={s.spin} />
            ) : shown.next ? (
              <Press testID={`${testID}-show-more`} onPress={more} style={[s.more, { backgroundColor: colors.surfaceTertiary, borderColor: colors.rim }]}>
                <Txt v="label">Show more</Txt>
              </Press>
            ) : null
          }
        />
      </View>
    </Sheet>
  );
}

const s = StyleSheet.create({
  body: { flex: 1, paddingHorizontal: space.xl, gap: space.sm },
  search: { height: 46, borderRadius: radius.pill, borderWidth: 1, paddingHorizontal: space.lg, fontSize: 15 },
  item: { minHeight: 48, justifyContent: "center", borderBottomWidth: StyleSheet.hairlineWidth },
  more: { alignSelf: "flex-start", height: 40, paddingHorizontal: space.xl, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", marginVertical: space.md },
  spin: { marginVertical: space.lg },
});
