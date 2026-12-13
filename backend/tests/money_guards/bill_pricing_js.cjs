// Runs the website's own billPricing.js (read unchanged) on bill forms read from stdin (JSON list); prints priceBill of each.
// node bill_pricing_js.cjs [path to billPricing.js]
const fs = require('fs');
const path = require('path');
const { createRequire } = require('module');

const FRONTEND = '/app/frontend';
const need = createRequire(path.join(FRONTEND, 'package.json'));
const file = process.argv[2] || path.join(FRONTEND, 'src/components/ledger/billPricing.js');
const { code } = need('@babel/core').transformSync(fs.readFileSync(file, 'utf8'), {
  filename: file, babelrc: false, configFile: false, plugins: [need.resolve('@babel/plugin-transform-modules-commonjs')] });
const mod = { exports: {} };
new Function('module', 'exports', 'require', code)(mod, mod.exports, need);
const forms = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(forms.map(form => mod.exports.priceBill(form))));
