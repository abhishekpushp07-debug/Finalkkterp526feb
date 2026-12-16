const KEY = "device_key";
const SIGN_IN = "sign_in";

export const readKey = async () => sessionStorage.getItem(KEY);
export const keepKey = async (value: string) => sessionStorage.setItem(KEY, value);
export const forgetKey = async () => sessionStorage.removeItem(KEY);

/** D-16: the last website sign-in = company code + phone only (never the PIN, never the token). */
export type SignIn = { code: string; phone: string };

export async function readSignIn(): Promise<SignIn | null> {
  const kept = sessionStorage.getItem(SIGN_IN);
  if (!kept) return null;
  try {
    const v = JSON.parse(kept) as SignIn;
    return v.code && v.phone ? { code: v.code, phone: v.phone } : null;
  } catch {
    return null;
  }
}
export const keepSignIn = async (v: SignIn) => sessionStorage.setItem(SIGN_IN, JSON.stringify({ code: v.code, phone: v.phone }));
export const forgetSignIn = async () => sessionStorage.removeItem(SIGN_IN);
