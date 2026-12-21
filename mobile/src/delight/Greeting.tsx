import { StyleSheet, View } from "react-native";

import { greetingOf, greetLine } from "@/src/delight/greeting";
import { useSession } from "@/src/door";
import { Moon, Sun } from "@/src/icons";
import { useShell } from "@/src/shell";
import { space, useTheme } from "@/src/theme";
import { Txt } from "@/src/ui/Txt";

/** Phase 81 REQ-1280: "Suprabhat, <name>" at the top of Home; the name from the website's /version person, else the sign-in answer. */
export function Greeting() {
  const { colors } = useTheme();
  const { version } = useShell();
  const session = useSession();
  const name = (version.kind === "ok" && version.data.person?.name) || session?.person.name || "";
  const hour = new Date().getHours();
  const night = greetingOf(hour) === "Shubh ratri" || greetingOf(hour) === "Shubh sandhya";
  const Icon = night ? Moon : Sun;
  return (
    <View style={s.row} testID="home-greeting">
      <View style={[s.dot, { backgroundColor: colors.amberGlass, borderColor: colors.amberRim }]}>
        <Icon size={16} color={colors.amber} />
      </View>
      <Txt v="title" lines={1} fit testID="home-greeting-line" style={s.line}>
        {greetLine(hour, name)}
      </Txt>
    </View>
  );
}

const s = StyleSheet.create({
  row: { flexDirection: "row", alignItems: "center", gap: space.sm },
  dot: { width: 30, height: 30, borderRadius: 15, borderWidth: 1, alignItems: "center", justifyContent: "center" },
  line: { flex: 1 },
});
