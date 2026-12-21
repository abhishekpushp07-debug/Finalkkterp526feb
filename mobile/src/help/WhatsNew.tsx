import { useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";

import { LINES, newsDue, newsSeen } from "@/src/help/news";
import { Sparkles } from "@/src/icons";
import { radius, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Sheet } from "@/src/ui/Sheet";
import { Txt } from "@/src/ui/Txt";

/** The "Naya kya hai" glass sheet: 7 short lines and one "Theek hai". Closing (any way) marks this version as seen. */
export function WhatsNewSheet({ onClose }: { onClose: () => void }) {
  const { colors, tone } = useTheme();
  const close = () => {
    newsSeen();
    onClose();
  };
  return (
    <Sheet title="Naya kya hai" onClose={close} testID="whats-new">
      <View style={s.body}>
        {LINES.map((line, i) => (
          <View key={line} style={s.line}>
            <Sparkles size={16} color={tone.teal} />
            <Txt v="small" style={s.grow} testID={`whats-new-line-${i}`}>
              {line}
            </Txt>
          </View>
        ))}
        <Press testID="whats-new-ok" squish onPress={close} style={[s.ok, { backgroundColor: colors.bubble, borderColor: colors.bubbleRim, boxShadow: `0 0 14px ${colors.bubbleGlow}` }]}>
          <Txt v="card">Theek hai</Txt>
        </Press>
      </View>
    </Sheet>
  );
}

/** REQ-1361: once per app version, after the PIN (the shell only mounts signed in); later only from Settings → Madad. */
export function WhatsNewOnce() {
  const [show, setShow] = useState(false);
  useEffect(() => {
    let live = true;
    void newsDue().then((due) => live && setShow(due));
    return () => {
      live = false;
    };
  }, []);
  return show ? <WhatsNewSheet onClose={() => setShow(false)} /> : null;
}

const s = StyleSheet.create({
  body: { paddingHorizontal: space.xl, gap: space.md, paddingBottom: space.sm },
  line: { flexDirection: "row", gap: space.sm, alignItems: "flex-start" },
  grow: { flex: 1 },
  ok: { height: 50, borderRadius: radius.pill, borderWidth: 1, alignItems: "center", justifyContent: "center", marginTop: space.sm },
});
