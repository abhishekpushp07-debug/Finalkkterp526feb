import * as Haptics from "expo-haptics";
import { Platform } from "react-native";

/** Phase 81 REQ-1281/1284/1287: light haptics on a phone only (the web has none); a refusal from the OS is ignored. */
const NATIVE = Platform.OS !== "web";

/** Tab switch, the "+" bubble, a pin. */
export function tick() {
  if (NATIVE) void Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(() => undefined);
}

/** "Sab check ho gaya", a file is ready. */
export function cheer() {
  if (NATIVE) void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => undefined);
}
