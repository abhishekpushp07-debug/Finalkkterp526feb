import NetInfo, { useNetInfo } from "@react-native-community/netinfo";

// Phase 34 (F-34-1): only `isConnected` is read. NetInfo's own internet check would call
// https://clients3.google.com/generate_204 every minute on iPhone (Android answers it natively), and the app talks to
// https://sitepe.app only, so that check is off.
NetInfo.configure({ reachabilityShouldRun: () => false });

/** False only when the phone says there is no network ("Internet nahi hai"). */
export function useOnline(): boolean {
  return useNetInfo().isConnected !== false;
}
