import { FileDown } from "@/src/icons";
import { ScrollView, StyleSheet } from "react-native";

import { FORMAT, fileAsk } from "@/src/report/fileAsk";
import { FileButton } from "@/src/report/Footer";
import type { Params } from "@/src/report/types";
import { radius, space, useTheme } from "@/src/theme";
import { hideOverlay, showOverlay } from "@/src/ui/Overlay";
import { Press } from "@/src/ui/Press";
import { Sheet } from "@/src/ui/Sheet";
import { Txt } from "@/src/ui/Txt";

/**
 * Pocket 7b: the report's Excel / PDF in its title bar as well. A long report (Audit Trail, 51,888 rows) has its footer
 * buttons only after every row. The pill opens a sheet with the same FileButtons: same addresses, the same
 * runFile / job path, the same lines. The footer buttons stay. Shown only when the catalog lists files for the report.
 */
export function FilesPill({ id, params, files }: { id: string; params: Params; files: string[] }) {
  const { colors } = useTheme();
  const shown = files.filter((f): f is keyof typeof FORMAT => f in FORMAT);
  if (shown.length === 0) return null;
  const open = () => showOverlay(<FilesSheet id={id} params={params} files={shown} onClose={hideOverlay} />);
  return (
    <Press testID="report-files-pill" label="Files" slop={6} onPress={open} style={[s.pill, { backgroundColor: colors.bubble, borderColor: colors.rim }]}>
      <FileDown size={15} color={colors.onSurface} />
      <Txt v="label">Files</Txt>
    </Press>
  );
}

function FilesSheet({ id, params, files, onClose }: { id: string; params: Params; files: (keyof typeof FORMAT)[]; onClose: () => void }) {
  return (
    <Sheet title="Files" onClose={onClose} testID="files-sheet">
      <ScrollView contentContainerStyle={s.body}>
        {files.map((f) => {
          const { path, job } = fileAsk(id, f, params);
          return <FileButton key={f} testID={`files-sheet-${f}`} title={FORMAT[f]} icon={f} path={path} job={job} />;
        })}
      </ScrollView>
    </Sheet>
  );
}

const s = StyleSheet.create({
  // 44 high: the touch size (the title bar has the room)
  pill: { height: 44, flexDirection: "row", alignItems: "center", gap: 6, paddingHorizontal: space.lg, borderRadius: radius.pill, borderWidth: 1, flexShrink: 0 },
  body: { paddingHorizontal: space.xl, paddingBottom: space.md, gap: space.md, alignItems: "flex-start" },
});
