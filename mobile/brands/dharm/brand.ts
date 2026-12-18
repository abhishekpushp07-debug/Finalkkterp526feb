/**
 * The Dharm brand (default). Every brand-specific value the app reads (REQ-432). A brand is chosen by app.config.js
 * (BRAND=…) through src/brand.active.ts, so only one brand's file and art are ever in a bundle.
 */
export const BRAND = {
  /** The app's name, shown as the Home wordmark (app.json "name" says the same). */
  name: "धर्म",
  /** Darshan photos as the front door (hold 2 s). Off = the Welcome sheet is the front, quick PIN on a plain lock screen. */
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
  /** The Home wordmark's type: Devanagari (Noto Sans Devanagari). */
  wordmark: "hindi" as "hindi" | "latin",
  /** Phase 58 D-61: the empty / error illustration style (line-art lamp + lotus, or neutral shapes). */
  art: "lotus" as "lotus" | "shapes",
  /** Words that name the front door. */
  words: { backToFront: "Back to Darshan" },
  /** Icon set (the files app.json points at). */
  icons: {
    icon: "assets/images/icon.png",
    adaptive: "assets/images/adaptive-icon.png",
    monochrome: "assets/images/monochrome-icon.png",
    splash: "assets/images/splash-image.png",
  },
} as const;

/** The front-door photos (Darshan), in order; also the app-switcher cover. */
export const FRONT_PHOTOS: number[] = [
  require("@/assets/darshan/darshan_01.webp"),
  require("@/assets/darshan/darshan_02.webp"),
  require("@/assets/darshan/darshan_03.webp"),
  require("@/assets/darshan/darshan_04.webp"),
  require("@/assets/darshan/darshan_05.webp"),
  require("@/assets/darshan/darshan_06.webp"),
  require("@/assets/darshan/darshan_07.webp"),
  require("@/assets/darshan/darshan_08.webp"),
  require("@/assets/darshan/darshan_09.webp"),
  require("@/assets/darshan/darshan_10.webp"),
  require("@/assets/darshan/darshan_11.webp"),
  require("@/assets/darshan/darshan_12.webp"),
  require("@/assets/darshan/darshan_13.webp"),
  require("@/assets/darshan/darshan_14.webp"),
  require("@/assets/darshan/darshan_15.webp"),
  require("@/assets/darshan/darshan_16.webp"),
  require("@/assets/darshan/darshan_17.webp"),
  require("@/assets/darshan/darshan_18.webp"),
  require("@/assets/darshan/darshan_19.webp"),
  require("@/assets/darshan/darshan_20.webp"),
];
