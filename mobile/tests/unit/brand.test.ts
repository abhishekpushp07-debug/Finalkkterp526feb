/// <reference types="jest" />
/* eslint-disable @typescript-eslint/no-require-imports -- app.config.js is a CommonJS config file */
import { BRAND as CONTRACTPE, FRONT_PHOTOS as CP_PHOTOS } from "@/brands/contractpe/brand";
import { BRAND as DHARM, FRONT_PHOTOS as DHARM_PHOTOS } from "@/brands/dharm/brand";
import { BRAND } from "@/src/brand";

const fs: { readFileSync: (p: string, e: string) => string } = require("fs");
const path: { join: (...p: string[]) => string; resolve: (p: string) => string } = require("path");
const root = path.resolve("."); // jest runs in /app/mobile
const appJson = JSON.parse(fs.readFileSync(path.join(root, "app.json"), "utf8")).expo;
const active = () => fs.readFileSync(path.join(root, "src", "brand.active.ts"), "utf8");
const makeConfig = require(path.join(root, "app.config.js"));

// Phase 43 pocket 8
describe("brand switch", () => {
  const saved = process.env.BRAND;
  afterAll(() => {
    delete process.env.BRAND;
    makeConfig({ config: appJson }); // back to the default brand file
    if (saved !== undefined) process.env.BRAND = saved;
  });

  it("the default brand is Dharm, exactly as today", () => {
    expect(BRAND).toBe(DHARM);
    expect(DHARM.name).toBe("धर्म");
    expect(DHARM.darshan).toBe(true);
    expect(DHARM.server).toBe("https://sitepe.app");
    expect(DHARM_PHOTOS).toHaveLength(20);
    expect(active()).toContain("@/brands/dharm/brand");
  });

  it("without BRAND, app.config.js returns app.json unchanged (package com.dharm.darshan)", () => {
    delete process.env.BRAND;
    const out = makeConfig({ config: appJson });
    expect(out).toEqual(appJson);
    expect(out.android.package).toBe("com.dharm.darshan");
    expect(active()).toContain("@/brands/dharm/brand");
  });

  it("BRAND=contractpe swaps only name, package and art", () => {
    process.env.BRAND = "contractpe";
    const out = makeConfig({ config: appJson });
    expect(out.name).toBe("ContractPe");
    expect(out.android.package).not.toBe("com.dharm.darshan");
    expect(out.icon).toContain("brands/contractpe");
    expect(out.android.adaptiveIcon.foregroundImage).toContain("brands/contractpe");
    expect(out.android.permissions).toEqual(appJson.android.permissions);
    expect(out.android.blockedPermissions).toEqual(appJson.android.blockedPermissions);
    expect(active()).toContain("@/brands/contractpe/brand");
    delete process.env.BRAND;
    makeConfig({ config: appJson });
    expect(active()).toContain("@/brands/dharm/brand");
  });

  it("ContractPe has no deity and no Dharm words", () => {
    expect(CONTRACTPE.darshan).toBe(false);
    expect(CP_PHOTOS).toEqual([]);
    const words = JSON.stringify([CONTRACTPE.name, CONTRACTPE.welcome, CONTRACTPE.words, CONTRACTPE.icons]);
    expect(words).not.toMatch(/धर्म|darshan|deity/i);
    expect(fs.readFileSync(path.join(root, "brands", "contractpe", "brand.ts"), "utf8")).not.toMatch(/धर्म|assets\/darshan/);
  });
});
