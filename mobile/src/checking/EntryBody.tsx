import { PencilLine } from "lucide-react-native";
import { StyleSheet, View } from "react-native";

import type { Detail, Edit } from "@/src/checking/types";
import { moment, show } from "@/src/format";
import { RowCard } from "@/src/report/Rows";
import { Facts } from "@/src/report/Simple";
import type { TableBlock } from "@/src/report/types";
import { space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Txt } from "@/src/ui/Txt";

const LINES: TableBlock["columns"] = [
  { key: "item", label: "Item", kind: "text" },
  { key: "amount", label: "Amount", kind: "money2" },
  { key: "quantity", label: "Quantity", kind: "qty" },
  { key: "unit", label: "Unit", kind: "text" },
  { key: "rate", label: "Rate", kind: "money2" },
];

const said = (v: unknown) => (v === null || v === undefined || v === "" ? "—" : typeof v === "object" ? JSON.stringify(v) : String(v));

function EditCard({ edit, testID }: { edit: Edit; testID: string }) {
  const { colors } = useTheme();
  return (
    <GlassCard testID={testID} style={s.edit}>
      <View style={s.editHead}>
        <PencilLine size={14} color={colors.sky} />
        <Txt v="label" style={s.grow} lines={1}>
          {edit.by}
        </Txt>
        <Txt v="caption" muted>
          {moment(edit.at)}
        </Txt>
      </View>
      {edit.fields.map((f, i) => (
        <View key={`${f.field}-${i}`} style={[s.change, { borderTopColor: colors.divider }]}>
          <Txt v="caption" muted>
            {f.field}
          </Txt>
          <Txt v="small">
            <Txt v="small" color={colors.roseInk}>
              {said(f.old)}
            </Txt>
            {"  →  "}
            <Txt v="small" color={colors.teal}>
              {said(f.new)}
            </Txt>
          </Txt>
        </View>
      ))}
    </GlassCard>
  );
}

/** One entry's facts, lines and after-save edits, drawn with the report renderer's own facts and table cards. */
export function EntryBody({ detail, testID }: { detail: Detail; testID: string }) {
  const facts = detail.facts.flatMap((f): [string, string][] => (typeof f === "string" ? [] : [[f.label, show(f.value, f.kind)]]));
  const lines = detail.lines ?? [];
  const edits = detail.edits ?? [];
  const table: TableBlock = { type: "table", title: "Lines", columns: LINES, rows: lines };
  return (
    <>
      <Facts testID={`${testID}-facts`} block={{ type: "facts", items: facts }} />
      {lines.length > 0 ? (
        <View style={s.group} testID={`${testID}-lines`}>
          <Txt v="card">Lines</Txt>
          {lines.map((line, i) => (
            <RowCard key={i} table={table} row={line} testID={`${testID}-line-${i}`} />
          ))}
        </View>
      ) : null}
      {edits.length > 0 ? (
        <View style={s.group} testID={`${testID}-edits`}>
          <Txt v="card">Edits</Txt>
          {edits.map((edit, i) => (
            <EditCard key={edit.id} edit={edit} testID={`${testID}-edit-${i}`} />
          ))}
        </View>
      ) : null}
    </>
  );
}

const s = StyleSheet.create({
  group: { gap: space.sm },
  grow: { flex: 1 },
  edit: { padding: space.lg, gap: space.sm },
  editHead: { flexDirection: "row", alignItems: "center", gap: space.sm },
  change: { borderTopWidth: StyleSheet.hairlineWidth, paddingTop: space.sm, gap: 2 },
});
