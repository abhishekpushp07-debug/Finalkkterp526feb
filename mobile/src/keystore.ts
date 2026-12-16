import * as SecureStore from "expo-secure-store";

const KEY = "device_key";
const SIGN_IN = "sign_in";

export const readKey = () => SecureStore.getItemAsync(KEY);
export const keepKey = (value: string) => SecureStore.setItemAsync(KEY, value);
export const forgetKey = () => SecureStore.deleteItemAsync(KEY);

/** D-16: the last website sign-in = company code + phone only (never the PIN, never the token). */
export type SignIn = { code: string; phone: string };

export async function readSignIn(): Promise<SignIn | null> {
  const kept = await SecureStore.getItemAsync(SIGN_IN);
  if (!kept) return null;
  try {
    const v = JSON.parse(kept) as SignIn;
    return v.code && v.phone ? { code: v.code, phone: v.phone } : null;
  } catch {
    return null;
  }
}
export const keepSignIn = (v: SignIn) => SecureStore.setItemAsync(SIGN_IN, JSON.stringify({ code: v.code, phone: v.phone }));
export const forgetSignIn = () => SecureStore.deleteItemAsync(SIGN_IN);
