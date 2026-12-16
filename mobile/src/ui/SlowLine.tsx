import { useEffect, useState } from "react";
import { StyleSheet, View } from "react-native";
import Animated, { FadeIn } from "react-native-reanimated";

import { motion } from "@/src/theme";
import { Txt } from "@/src/ui/Txt";

/** Phase 36 pocket 6: under a skeleton, after 3 s without an answer, one calm line (its space is kept from the start, so
 * nothing jumps). The read itself is unchanged: it still ends at the door's 20 s limit with "Internet nahi hai" + Try again. */
export function SlowLine({ testID }: { testID: string }) {
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    const t = setTimeout(() => setSlow(true), 3000);
    return () => clearTimeout(t);
  }, []);
  return (
    <View style={s.box}>
      {slow ? (
        <Animated.View entering={FadeIn.duration(motion.base)}>
          <Txt v="small" muted testID={testID}>
            Thoda waqt lag raha hai…
          </Txt>
        </Animated.View>
      ) : null}
    </View>
  );
}

const s = StyleSheet.create({ box: { height: 18 } });
