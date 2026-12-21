/**
 * Phase 83 REQ-1321: the fonts a phone loads. On a phone every word is drawn in NotoSans (`font()`; letters it lacks come
 * from the phone's own fonts, as before) and only the Bold Devanagari face is asked for by name (`hindi("Bold")`), so the
 * three other Devanagari weights are not shipped. The web keeps all eight (`fontFiles.web.ts`, its font stacks name them).
 */
export const fontFiles = {
  "NotoSans-Regular": require("@/assets/fonts/NotoSans-Regular.ttf"),
  "NotoSans-Medium": require("@/assets/fonts/NotoSans-Medium.ttf"),
  "NotoSans-SemiBold": require("@/assets/fonts/NotoSans-SemiBold.ttf"),
  "NotoSans-Bold": require("@/assets/fonts/NotoSans-Bold.ttf"),
  "NotoSansDevanagari-Bold": require("@/assets/fonts/NotoSansDevanagari-Bold.ttf"),
};
