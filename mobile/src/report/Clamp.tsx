import { useState } from "react";
import { StyleSheet, View } from "react-native";

import { font, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** Small / caption line height (Txt D-55). */
const LINE = 17;

/**
 * Phase 68 REQ-1020: a website text longer than 2 lines shows 2 lines + "aur padho" and opens in place (the same words).
 * Measured as drawn: the text is drawn whole first and folded only when it is taller than 2 lines.
 */
export function Clamp({ text, testID, v = "small", style }: { text: string; testID: string; v?: "small" | "caption"; style?: object }) {
  const { colors } = useTheme();
  const [long, setLong] = useState(false);
  const [open, setOpen] = useState(false);
  return (
    <View style={style} onLayout={(e) => !long && e.nativeEvent.layout.height > 2 * LINE + 2 && setLong(true)}>
      <Txt v={v} muted testID={testID} lines={long && !open ? 2 : undefined}>
        {text}
      </Txt>
      {long && !open ? (
        <Press testID={`${testID}-more`} label="aur padho" slop={{ top: 8, bottom: 8 }} onPress={() => setOpen(true)} style={s.more}>
          <Txt v="caption" color={colors.onSurfaceSecondary} style={s.moreText}>
            aur padho
          </Txt>
        </Press>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({
  more: { minHeight: 32, minWidth: 64, justifyContent: "center", alignSelf: "flex-start" },
  moreText: { fontFamily: font("SemiBold"), textDecorationLine: "underline" },
});
