// usage: node scripts/a11y/explore.mjs  → testIDs + interactive list of Home (to plan the audit routes)
import { interactive, open, testIds } from "./rig.mjs";

const { browser, page } = await open();
await page.waitForTimeout(2500);
console.log(JSON.stringify((await testIds(page)).filter((t) => !/^darshan/.test(t))));
console.log(JSON.stringify(await interactive(page)));
await browser.close();
