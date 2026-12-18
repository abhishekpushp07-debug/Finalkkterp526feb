/**
 * ContractPe placeholder brand (Phase 43, dev switch BRAND=contractpe only). Public, no deity, open sign-up: the app
 * opens straight to the Welcome sheet and the quick PIN sits on a plain lock screen. The real ContractPe app is its own
 * Emergent project (BRAND.md); the values marked "placeholder" are decided there.
 */
export const BRAND = {
  name: "ContractPe",
  darshan: false,
  /** placeholder until ContractPe's own server is decided (Phase 43 pocket 6) */
  server: "https://sitepe.app",
  signUpVisible: true,
  welcome: {
    title: "Welcome to ContractPe",
    line: "Sign in with your company code, phone and PIN",
    linkCode: "I have a link code",
  },
  /** Latin wordmark (Noto Sans). */
  wordmark: "latin" as "hindi" | "latin",
  /** Phase 58 D-61: the empty / error illustration style (neutral shapes for this brand). */
  art: "shapes" as "lotus" | "shapes",
  words: { backToFront: "Back to sign in" },
  icons: {
    icon: "brands/contractpe/icon.png",
    adaptive: "brands/contractpe/adaptive-icon.png",
    monochrome: "brands/contractpe/monochrome-icon.png",
    splash: "brands/contractpe/splash-image.png",
  },
} as const;

/** No front-door photos: nothing of the other brand's art is in this bundle. */
export const FRONT_PHOTOS: number[] = [];
