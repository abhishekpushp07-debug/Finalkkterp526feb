import { StyleSheet, View } from "react-native";

import type { Report } from "@/src/pipeline";
import { chips } from "@/src/report/views";
import { space } from "@/src/theme";
import { LiquidTabs } from "@/src/ui/Bubble";
import { Txt } from "@/src/ui/Txt";

/** D-30: the "दिखाओ" chooser under the report title: Flux lens chips, the report itself first, then its views. */
export function Dikhao({ report, views, value, onChange }: { report: Report; views: Report[]; value: string; onChange: (id: string) => void }) {
  return (
    <View testID="dikhao" style={s.wrap} accessibilityRole="tablist" accessibilityLabel="दिखाओ">
      <Txt v="label" muted style={s.title}>
        दिखाओ
      </Txt>
      <LiquidTabs items={chips(report, views)} value={value} onChange={onChange} testPrefix="dikhao-chip" />
    </View>
  );
}

const s = StyleSheet.create({
  wrap: { marginHorizontal: -space.lg },
  title: { paddingHorizontal: space.lg },
});
