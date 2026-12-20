import { StyleSheet, View } from "react-native";

import type { Report } from "@/src/pipeline";
import { chips } from "@/src/report/views";
import { gutter } from "@/src/theme";
import { LiquidTabs } from "@/src/ui/Bubble";
import { Txt } from "@/src/ui/Txt";

/** D-30: the "दिखाओ" chooser under the report title: Flux lens chips, the report itself first, then its views (website names). */
export function Dikhao({ report, views, value, onChange }: { report: Report; views: Report[]; value: string; onChange: (id: string) => void }) {
  // 5.5.1 §6.3 (W-47): a chosen roop that says whose roop it is (`form_of`) gets the small line "<report> ka roop"
  const chosen = views.find((v) => v.id === value);
  const roop = chosen?.form_of ? (chosen.form_of === report.id ? report.name : (views.find((v) => v.id === chosen.form_of)?.name ?? report.name)) : null;
  return (
    <View testID="dikhao" style={s.wrap} accessibilityRole="tablist" accessibilityLabel="दिखाओ">
      <Txt v="label" muted style={s.title}>
        दिखाओ
      </Txt>
      <LiquidTabs heavy items={chips(report, views)} value={value} onChange={onChange} testPrefix="dikhao-chip" />
      {roop ? (
        <Txt v="caption" muted style={s.title} testID="dikhao-form-of">
          {`${roop} ka roop`}
        </Txt>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { marginHorizontal: -gutter },
  title: { paddingHorizontal: gutter },
});
