import { HOST, openSession } from "@/src/door";
import { keepSignIn, type SignIn } from "@/src/keystore";

/**
 * Website sign-in (`<host>/api/auth/*`, the same host as the pipeline base). The token is kept in memory only
 * (the door session) and used as the Bearer for /api/owner-app/v1, so every existing door rule applies to it.
 */
export type Reply<T> = { kind: "ok"; data: T } | { kind: "line"; line: string; status: number };

type User = { name: string; is_owner?: boolean };
type Signed = { token?: string; user?: User; company?: { code: string }; pin_step?: string };
export type NewCompany = { token: string; company_code: string; user: User };
export type Joined = { status: string; message?: string };

const ASK_MS = 20_000;
const OFFLINE = "Internet nahi hai";

/** The website's own words for a refusal, read the same way its sign-in page reads them (utils/authForm.js). */
function lineOf(status: number, body: unknown): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const said = detail.map((d) => (typeof d?.msg === "string" ? d.msg : "")).filter(Boolean);
    if (said.length) return said.join(" ");
  }
  if (status === 451) return "";
  if (status === 429) return "Too many attempts. Please wait before trying again.";
  if (status >= 500) return "Service temporarily unavailable. Please try again shortly.";
  return "Unable to continue. Please try again.";
}

async function ask<T>(path: string, body: object): Promise<Reply<T>> {
  const stop = new AbortController();
  const timer = setTimeout(() => stop.abort(), ASK_MS);
  try {
    const res = await fetch(`${HOST}/api/auth${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), cache: "no-store", signal: stop.signal });
    const data = await res.json().catch(() => null);
    if (res.ok) return { kind: "ok", data: data as T };
    return { kind: "line", line: lineOf(res.status, data), status: res.status };
  } catch {
    return { kind: "line", line: OFFLINE, status: 0 };
  } finally {
    clearTimeout(timer);
  }
}

const tidyCode = (code: string) => code.replace(/\s/g, "").toUpperCase();

/** Open the app's session with a website token (memory only) and remember code + phone (D-16). */
async function begin(token: string, user: User, who: SignIn) {
  await keepSignIn(who);
  openSession({ token, person: { name: user.name, owner: Boolean(user.is_owner) }, code: who.code });
}

/** REQ-252/253: sign in; a token opens Home. A first-PIN step (old account) is made on the website, never here. */
export async function login(code: string, phone: string, pin: string): Promise<Reply<null>> {
  const a = await ask<Signed>("/login", { company_code: tidyCode(code), phone: phone.trim(), pin });
  if (a.kind === "line") return a;
  const { token, user, company, pin_step } = a.data ?? {};
  if (token && user) {
    await begin(token, user, { code: company?.code ?? tidyCode(code), phone: phone.trim() });
    return { kind: "ok", data: null };
  }
  if (pin_step === "create") return { kind: "line", line: "Set your 4-digit PIN on the website first, then sign in here.", status: 200 };
  return { kind: "line", line: "Enter your 4-digit PIN to sign in", status: 200 };
}

/** REQ-255: a new company; the answer carries its code and a session token (opened after the code is shown). */
export const signupCompany = (f: { company: string; owner: string; phone: string; digits: string; pin: string; confirm: string }) =>
  ask<NewCompany>("/signup/company", { company_name: f.company.trim(), phone: f.phone.trim(), owner_name: f.owner.trim(), owner_digits_4: f.digits, pin: f.pin, confirm_pin: f.confirm });

/** After the new company code is shown: sign in with the token the sign-up gave. */
export const enterNewCompany = (c: NewCompany, phone: string) => begin(c.token, c.user, { code: c.company_code, phone: phone.trim() });

/** REQ-256: a join request; the person stays pending until the Owner approves it on the website. */
export const signupEmployee = (f: { code: string; name: string; phone: string; pin: string; confirm: string }) =>
  ask<Joined>("/signup/employee", { company_code: tidyCode(f.code), phone: f.phone.trim(), name: f.name.trim(), pin: f.pin, confirm_pin: f.confirm });

/** D-17 quick PIN: remembered code + phone + PIN; any refusal is silent (the caller shows nothing). */
export async function quickLogin(who: SignIn, pin: string): Promise<void> {
  await login(who.code, who.phone, pin);
}
