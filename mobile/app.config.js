/* global __dirname */
// Phase 43 pocket 5: one codebase, two brands. Default (no BRAND, or BRAND=dharm) = app.json exactly as it is
// (धर्म, package com.dharm.darshan); nothing is changed. `BRAND=contractpe` is a DEV switch only: it points the
// bundle at brands/contractpe (src/brand.active.ts) and swaps the name / package / icons / splash for that run.
// ContractPe's real app is a separate Emergent project (see BRAND.md); its package is set there, never here.
const fs = require("fs");
const path = require("path");

const BRANDS = {
  dharm: null,
  contractpe: {
    name: "ContractPe",
    slug: "contractpe",
    scheme: "contractpe",
    package: "com.contractpe.app",
    background: "#F4F6F8",
    dir: "./brands/contractpe",
  },
};

function activeFile(brand) {
  const file = path.join(__dirname, "src", "brand.active.ts");
  const want = `// Written by app.config.js (BRAND=${brand}). Only this brand's file is in the bundle. Do not edit by hand.\nexport { BRAND, FRONT_PHOTOS } from "@/brands/${brand}/brand";\n`;
  if (!fs.existsSync(file) || fs.readFileSync(file, "utf8") !== want) fs.writeFileSync(file, want);
}

module.exports = ({ config }) => {
  const key = process.env.BRAND === "contractpe" ? "contractpe" : "dharm";
  activeFile(key);
  const b = BRANDS[key];
  if (!b) return config;
  const splash = (p) => (Array.isArray(p) && p[0] === "expo-splash-screen" ? ["expo-splash-screen", { ...p[1], image: `${b.dir}/splash-image.png`, backgroundColor: b.background, ...(p[1]?.dark ? { dark: { ...p[1].dark, image: `${b.dir}/splash-image.png` } } : {}) }] : p);
  return {
    ...config,
    name: b.name,
    slug: b.slug,
    scheme: b.scheme,
    icon: `${b.dir}/icon.png`,
    backgroundColor: b.background,
    ios: { ...config.ios, bundleIdentifier: b.package },
    android: {
      ...config.android,
      package: b.package,
      adaptiveIcon: { foregroundImage: `${b.dir}/adaptive-icon.png`, monochromeImage: `${b.dir}/monochrome-icon.png`, backgroundColor: b.background },
    },
    web: { ...config.web, favicon: `${b.dir}/favicon.png` },
    plugins: (config.plugins ?? []).map(splash),
  };
};
