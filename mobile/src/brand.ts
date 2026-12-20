/**
 * D-22 / REQ-432 brand file: every brand-specific value of the app is read from here. The values live in
 * brands/<brand>/brand.ts; app.config.js picks the brand (default Dharm, dev switch BRAND=contractpe) by writing
 * src/brand.active.ts, so only one brand is ever in a bundle. See BRAND.md.
 */
export { BRAND } from "./brand.active";
/** F-73b: the public Privacy Policy and Account delete pages (Play). Both brands use the same pages. */
export const LEGAL = { privacy: "https://sitepe.app/privacy", deleteAccount: "https://sitepe.app/delete-account" } as const;
