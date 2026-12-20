import { useEffect, useRef } from "react";
import { StyleSheet } from "react-native";

import { useOnline } from "@/src/checking/online";

import { radius, space, useTheme } from "@/src/theme";
import { GlassCard } from "@/src/ui/Glass";
import { Illustration } from "@/src/ui/Illustration";
import { LiquidFill } from "@/src/ui/Liquid";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** The door's own words for "no answer" (src/door.ts). */
export const OFFLINE_LINE = "Internet nahi hai";

export function Problem({ line, onAgain, testID, again = "Try again" }: { line: string; onAgain?: () => void; testID: string; again?: string }) {
  const { colors } = useTheme();
  // Phase 36 pocket 5: a read that failed with no internet asks again once by itself when the phone is back online
  // (the same Try again the person would tap); refusals and website lines never repeat by themselves.
  const online = useOnline();
  const was = useRef(online);
  useEffect(() => {
    if (!was.current && online && line === OFFLINE_LINE) onAgain?.();
    was.current = online;
  }, [online, line, onAgain]);
  return (
    <GlassCard testID={testID} style={s.card}>
      <Illustration kind="error" size={56} />
      <Txt v="title" style={s.text} testID={`${testID}-line`}>
        {line}
      </Txt>
      {onAgain ? (
        <Press testID={`${testID}-try-again`} onPress={onAgain} style={[s.again, { borderColor: colors.rim }]}>
          <LiquidFill round={20} />
          <Txt v="label" color={colors.ink}>
            {again}
          </Txt>
        </Press>
      ) : null}
    </GlassCard>
  );
}

const s = StyleSheet.create({
  // D-61: illustration, the line as Title, the action pill: one centred set
  card: { padding: space.lg, gap: space.md, alignItems: "center" },
  text: { textAlign: "center" },
  again: { height: 40, paddingHorizontal: space.xl, borderRadius: radius.pill, borderWidth: 1, justifyContent: "center", overflow: "hidden" },
});
