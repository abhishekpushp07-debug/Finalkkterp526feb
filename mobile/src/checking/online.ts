import { useNetInfo } from "@react-native-community/netinfo";

/** False only when the phone says there is no network ("Internet nahi hai"). */
export function useOnline(): boolean {
  return useNetInfo().isConnected !== false;
}
