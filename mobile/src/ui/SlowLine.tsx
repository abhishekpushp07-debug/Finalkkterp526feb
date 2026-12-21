import { useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";
import Animated, { FadeIn } from "react-native-reanimated";

import { motion, space, useTheme } from "@/src/theme";
import { Press } from "@/src/ui/Press";
import { Txt } from "@/src/ui/Txt";

/** Phase 36 pocket 6: under a skeleton, after 3 s without an answer, one calm line (its space is kept, nothing jumps).
 * Phase 82 REQ-1304: after 8 s "Thoda dheere chal raha hai…" + "Dobara" (asks again; `onAgain`). The door's 20 s limit is unchanged. */
export function SlowLine({ testID, onAgain }: { testID: string; onAgain?: () => void }) {
  const [{ colors }, [step, setStep], [round, setRound]] = [useTheme(), useState(0), useState(0)];
  useEffect(() => {
    const t = [setTimeout(() => setStep(1), 3000), setTimeout(() => setStep(2), 8000)];
    return () => t.forEach(clearTimeout);
  }, [round, setStep]);
  return (
    <View style={s.box}>
      {step ? (
        <Animated.View key={step} entering={FadeIn.duration(motion.base)} style={s.row}>
          <Txt v="small" muted testID={testID}>{step === 1 ? "Thoda waqt lag raha hai…" : "Thoda dheere chal raha hai…"}</Txt>
          {step === 2 && onAgain ? <Press testID={`${testID}-again`} label="Dobara" slop={12} onPress={() => (setStep(0), setRound(round + 1), onAgain())}><Txt v="label" color={colors.teal}>Dobara</Txt></Press> : null}
        </Animated.View>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({ box: { height: 18 }, row: { flexDirection: "row", alignItems: "center", gap: space.md } });
