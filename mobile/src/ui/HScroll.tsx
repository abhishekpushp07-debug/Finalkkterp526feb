import { LinearGradient } from "expo-linear-gradient";
import { type ReactNode, useState } from "react";
import { ScrollView, type StyleProp, StyleSheet, View, type ViewStyle } from "react-native";

import { useTheme } from "@/src/theme";

/**
 * D-59: a horizontal row that is wider than the screen shows a soft fade on its right edge (the scroll hint) until
 * it is scrolled to its end. Draw only: the row, its items and their taps are the same.
 */
export function HScroll({ contentContainerStyle, children }: { contentContainerStyle?: StyleProp<ViewStyle>; children: ReactNode }) {
  const { colors } = useTheme();
  const [box, setBox] = useState(0);
  const [inner, setInner] = useState(0);
  const [x, setX] = useState(0);
  const more = inner > box + 1 && x + box < inner - 4;
  return (
    <View>
      <ScrollView
        horizontal
        showsHorizontalScrollIndicator={false}
        contentContainerStyle={contentContainerStyle}
        onLayout={(e) => setBox(e.nativeEvent.layout.width)}
        onContentSizeChange={(w) => setInner(w)}
        onScroll={(e) => setX(e.nativeEvent.contentOffset.x)}
        scrollEventThrottle={32}
      >
        {children}
      </ScrollView>
      {more ? <LinearGradient pointerEvents="none" colors={[`${colors.surface}00`, colors.surface]} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={s.fade} /> : null}
    </View>
  );
}

const s = StyleSheet.create({
  fade: { position: "absolute", right: 0, top: 0, bottom: 0, width: 32 },
});
