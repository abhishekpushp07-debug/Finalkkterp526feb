# CS5-S4 Rollback

## 1-Step Rollback
**Option A (Instant, zero risk):** Don't add `?debugSpec=1` to URL. Panel never renders.

**Option B (Code removal):**
1. Remove import from `CompanyReportPage.js`:
   `import DebugSpecPanel from '../components/debug/DebugSpecPanel';`
2. Remove the render block:
   `{debugSpec && <DebugSpecPanel ... />}`
3. Remove the `debugSpec` const and `effectiveSpec`/`effectiveSource`/`receivedMeta` computations
4. Delete file: `frontend/src/components/debug/DebugSpecPanel.js`

## No Backend Changes
CS5-S4 is 100% frontend. No flags changed. No API changes.

## Date
2026-02-27
