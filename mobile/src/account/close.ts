import { call } from "@/src/door";

/** 5.4 §6: `GET /account/close` — the open request (or null), whether this person is the Owner, the 30 days, the company. */
export type Ask = {
  id: string;
  user_name?: string;
  kind?: "staff" | "owner" | string;
  status?: string;
  reason?: string | null;
  asked_at?: string | null;
  asked_via?: string | null;
  closes_at?: string | null;
};
export type CloseState = { ask: Ask | null; owner: boolean; close_days: number; company?: { name: string; code: string; closes_at: string | null } | null };

/** The Owner's list of staff requests, read tolerantly (a list, or `requests` / `items` / `asks`). */
export function requestsOf(data: unknown): Ask[] {
  if (Array.isArray(data)) return data as Ask[];
  const d = (data ?? {}) as Record<string, unknown>;
  const got = d.requests ?? d.items ?? d.asks;
  return Array.isArray(got) ? (got as Ask[]).filter((a) => a && typeof a.id === "string") : [];
}

/** A refusal (wrong PIN = 403, a closed account …) comes back as the website's own line; null = done. */
const said = async (path: string, body: object): Promise<string | null> => {
  const a = await call(path, body, undefined, 0);
  if (a.kind === "ok" || a.kind === "gone") return null;
  return a.kind === "line" ? a.line : "Thodi der me dobara";
};

/** Staff: `{pin, reason}`. Owner (company close): the website also needs `company_code` typed again (W-36, not in the guide). */
export const askClose = (pin: string, reason: string, companyCode?: string) =>
  said("/account/close", { pin, reason: reason.trim(), ...(companyCode ? { company_code: companyCode } : {}) });
export const cancelClose = () => said("/account/close/cancel", {});
export const decide = (id: string, verdict: "approve" | "decline", pin: string) => said(`/account/close/requests/${id}/${verdict}`, { pin });

/** The website's own words on its Settings → Account page (/settings/account), shown the same in the app. */
export const WORDS = {
  signOut: "Aapke saare session band: yeh browser, doosre computer aur har phone. Dobara aane ke liye apne PIN se sign in kijiye.",
  staff: "Owner ki manzoori ke baad aapka account band hoga: aap website aur app me sign in nahi kar payenge, har session aur juda phone band. Aapki likhi entries company ke hisaab me waise hi rahengi.",
  owner: (days: number) =>
    `Owner ka account = poori company. Maang ke ${days} din baad company band: koi sign in nahi kar payega, har session ruk jayega. Tab tak sab pehle jaisa chalega aur aap maang wapas le sakte hain. Koi entry ya hisaab mitaya nahi jaata.`,
  approve: "Manzoor karte hi us vyakti ka account band: sign in nahi, har session aur juda phone band. Unki entries hisaab me rehti hain.",
};

/** D-51: POST /sign-out ends every session of this person (website, other computers, phones); a failed call stays silent. */
export const signOutEverywhere = () => call("/sign-out", {}, undefined, 0, { timeout: 8000 });
