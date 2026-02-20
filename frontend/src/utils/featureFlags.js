/**
 * Site Pe ERP — Feature Flags
 *
 * USAGE:
 *   import { FF_UI_THEME_V1, FF_MULTISELECT_V1 } from '../utils/featureFlags';
 *   if (FF_UI_THEME_V1) { ... }
 *
 * TOGGLE: Change false → true to enable a feature. Hot reload will pick it up.
 *
 * PHASES:
 *   Phase 1 — FF_UI_THEME_V1:        Dashboard theme uniformity
 *   Phase 2 — FF_MULTISELECT_V1:     All eligible filter dropdowns → multi-select
 *   Per-module flags below for granular rollout.
 *
 * ROLLBACK: Set flag to false. ERP reverts to original behaviour instantly.
 */

// ── Master Flags ──────────────────────────────────────────────────────────────
export const FF_UI_THEME_V1       = false;  // Phase 1: Uniform theme tokens everywhere
export const FF_MULTISELECT_V1    = false;  // Phase 2: Multi-select on all eligible filters

// ── Per-Module Multi-select Flags (children of FF_MULTISELECT_V1) ─────────────
// Set parent FF_MULTISELECT_V1 = true AND the module flag = true to enable per module.
export const FF_MULTISELECT_REPORTS_V1    = false;  // Report pages
export const FF_MULTISELECT_LISTS_V1      = false;  // List/table pages (Receipts, Transfers, etc.)
export const FF_MULTISELECT_INVENTORY_V1  = false;  // Inventory pages
export const FF_MULTISELECT_SALARY_V1     = false;  // Salary module
export const FF_MULTISELECT_ROZNAMCHA_V1  = false;  // Roznamcha pages
export const FF_MULTISELECT_FDBD_V1       = false;  // FD / BG pages

// ── Theme Module Flags (children of FF_UI_THEME_V1) ───────────────────────────
export const FF_THEME_DASHBOARD_V1  = true;   // Phase 1: Dashboard ← ENABLED
export const FF_THEME_LEDGERS_V1    = true;   // Phase 2: Ledgers ← ENABLED
export const FF_THEME_GOVTRECEIPT_V1 = false; // Phase 3: Govt Receipt
export const FF_THEME_REPORTS_V1    = false;  // Phase 4: Company Report / Reports
export const FF_THEME_EXPENSES_V1   = false;  // Phase 5: Other Expense
