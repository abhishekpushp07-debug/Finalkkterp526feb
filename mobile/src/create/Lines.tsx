import { Plus, X } from "@/src/icons";
import { StyleSheet, View } from "react-native";

import { type BoxProps, CreateField, Head } from "@/src/create/CreateField";
import { type Option, type Values, fillFrom, shownIf } from "@/src/create/model";
import { radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** A `lines` box (REQ-903): one card per line with the website's `columns`, add up to `most`, remove any. */
export function Lines(p: BoxProps) {
  const { field, value, test, onChange } = p;
  const { colors } = useTheme();
  const lines = Array.isArray(value) ? (value as Values[]) : [];
  const most = field.most ?? 50;
  const put = (i: number, k: string, v: unknown, picked?: Option[]) => {
    const fill = picked?.length === 1 ? fillFrom(p.form, k, picked[0]) : {};
    onChange(lines.map((l, n) => (n === i ? { ...l, [k]: v, ...fill } : l)), picked);
  };
  return (
    <View style={s.wrap} testID={test}>
      <Head field={field} test={test} />
      {lines.map((line, i) => (
        <View key={i} testID={`${test}-${i}`} style={[s.line, { borderColor: colors.rim, backgroundColor: colors.bubble }]}>
          <View style={s.top}>
            <Txt v="caption" muted>{`Line ${i + 1}`}</Txt>
            <Press testID={`${test}-${i}-remove`} label={`Line ${i + 1} hatao`} slop={8} onPress={() => onChange(lines.filter((_, n) => n !== i))} style={s.remove}>
              <X size={16} color={colors.roseInk} />
            </Press>
          </View>
          {(field.columns ?? []).filter((c) => shownIf(c, { ...p.values, ...line })).map((c) => (
            <CreateField key={c.key} {...p} field={c} value={line[c.key]} values={{ ...p.values, ...line }} test={`${test}-${i}-${c.key}`} onChange={(v, picked) => put(i, c.key, v, picked)} />
          ))}
        </View>
      ))}
      {lines.length < most ? (
        <Press testID={`${test}-add`} label="Line jodo" onPress={() => onChange([...lines, Object.fromEntries((field.columns ?? []).filter((c) => c.default != null).map((c) => [c.key, c.default]))])} style={[s.add, { borderColor: colors.bubbleRim }]}>
          <Plus size={16} color={colors.onSurface} />
          <Txt v="label">Line jodo</Txt>
        </Press>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { gap: space.sm },
  line: { borderRadius: radius.md, borderWidth: 1, padding: space.md, gap: space.md },
  top: { flexDirection: "row", alignItems: "center", justifyContent: "space-between" },
  remove: { width: 44, height: 36, alignItems: "center", justifyContent: "center" },
  add: { minHeight: 48, borderRadius: radius.pill, borderWidth: 1, borderStyle: "dashed", flexDirection: "row", alignItems: "center", justifyContent: "center", gap: space.sm },
});
