// Dev-only unit tests (Phase 31): `npx jest` / `npx jest --coverage`. Nothing here is imported by the app or bundled.
module.exports = {
  preset: "jest-expo",
  roots: ["<rootDir>/tests/unit"],
  // src/icons.ts imports each lucide icon file (Phase 33); Jest takes the CommonJS build of that file.
  moduleNameMapper: { "^@/(.*)$": "<rootDir>/$1", "^lucide-react-native/icons/(.*)$": "<rootDir>/node_modules/lucide-react-native/dist/cjs/icons/$1.js" },
  setupFiles: ["<rootDir>/tests/unit/setup.js"],
  collectCoverageFrom: ["src/door.ts", "src/format.ts", "src/filters/model.ts", "src/auth/client.ts", "src/masters/held.ts", "src/brand.ts", "src/checking/decide.ts", "src/checking/useDecision.ts"],
};
