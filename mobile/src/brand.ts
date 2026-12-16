/**
 * D-22 brand file: every brand-specific value of the app is read from here (REQ-263).
 * धर्म = Darshan on, release server https://sitepe.app. A later brand (e.g. ContractPe) changes only this file
 * (and its own app.json / icons / package in its own project).
 */
export const BRAND = {
  /** The app's name, shown as the Home wordmark. */
  name: "धर्म",
  /** Darshan photos as the front door (hold 2 s). Off = the Welcome sheet is the front. */
  darshan: true,
  /** The one Live server every release build uses (D-11); development reads EXPO_PUBLIC_API_BASE instead. */
  server: "https://sitepe.app",
  /** Show "New company" and "Join company" on the Welcome sheet. */
  signUpVisible: true,
  /** Welcome sheet words. */
  welcome: {
    title: "Welcome",
    line: "Same company code, phone and PIN as the SitePe website",
    linkCode: "I have a link code",
  },
  /** Icon set (the files app.json points at). */
  icons: {
    icon: "assets/images/icon.png",
    adaptive: "assets/images/adaptive-icon.png",
    monochrome: "assets/images/monochrome-icon.png",
  },
} as const;
