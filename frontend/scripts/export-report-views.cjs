// Makes backend/owner_app/website_views.js: the website's own report screen configs (components/reports/*ReportConfig.js), turned into plain
// JavaScript the phone pipeline runs (QuickJS) to draw a report exactly like the website's SectionReportView. Run: node scripts/export-report-views.cjs
const fs = require('fs');
const path = require('path');
const babel = require('@babel/core');

const SRC = path.join(__dirname, '..', 'src');
const OUT = path.join(__dirname, '..', '..', 'backend', 'owner_app', 'website_views.js');
const MODULES = ['components/reports/registerReportConfig.js', 'components/reports/incomeReportConfig.js', 'components/reports/financeReportConfig.js',
  'components/reports/companyReportConfig.js', 'components/reports/progressReportConfig.js', 'components/reports/controlReportConfig.js',
  'components/ledger/ledgerFormat.js', 'components/salary/salaryReportConfig.js'];
const STUBS = { react: 'module.exports = { createElement: function () { return null; }, Fragment: "f" };' };   // screen-only parts (buttons) are not drawn on the phone

const name = file => file.replace(/\.js$/, '');
const resolve = (from, request) => {
  if (STUBS[request]) return request;
  const full = path.normalize(path.join(path.dirname(from), request)).replace(/\\/g, '/');
  return MODULES.map(name).includes(full) ? full : `stub:${full}`;
};

let out = `// MADE BY frontend/scripts/export-report-views.cjs — do not edit. Website report configs for the phone pipeline.
var Intl = { NumberFormat: function (_, o) { return { format: function (v) { return __inr(v, o || {}); } }; } };
function __group(s) { var last = s.slice(-3), head = s.slice(0, -3); return head ? head.replace(/\\B(?=(\\d{2})+(?!\\d))/g, ',') + ',' + last : last; }
function __inr(v, o) { var n = Number(v), neg = n < 0, d = o.maximumFractionDigits == null ? 2 : o.maximumFractionDigits;
  var t = Math.abs(n).toFixed(d).split('.'), s = __group(t[0]) + (t[1] && Number(t[1]) || (o.minimumFractionDigits || 0) ? '.' + t[1] : '');
  return (neg ? '-' : '') + (o.style === 'currency' ? '\\u20b9' : '') + s; }
Number.prototype.toLocaleString = function (_, o) { return __inr(this, { maximumFractionDigits: (o && o.maximumFractionDigits) != null ? o.maximumFractionDigits : 3 }); };
var __defs = {}, __done = {};
function __req(id) { if (__done[id]) return __done[id].exports; var m = { exports: {} }; __done[id] = m;
  if (id.indexOf('stub:') === 0) { m.exports = new Proxy({}, { get: function () { return function () { return null; }; } }); return m.exports; }
  __defs[id](m, m.exports); return m.exports; }
`;
for (const [id, code] of Object.entries(STUBS)) out += `__defs[${JSON.stringify(id)}] = function (module, exports) { ${code} };\n`;
for (const file of MODULES) {
  const code = babel.transformSync(fs.readFileSync(path.join(SRC, file), 'utf8'), {
    filename: file, babelrc: false, configFile: false, presets: [[require.resolve('@babel/preset-react'), { runtime: 'classic' }]],
    plugins: [require.resolve('@babel/plugin-transform-modules-commonjs')],
  }).code.replace(/require\((['"])([^'"]+)\1\)/g, (_, q, request) => `__req(${JSON.stringify(resolve(name(file), request))})`);
  out += `__defs[${JSON.stringify(name(file))}] = function (module, exports) {\n${code}\n};\n`;
}
out += `
var __views = __req('components/reports/registerReportConfig');
// One answer of the website -> the view the website's screen would use, plus the cells its 'get' functions write. null = no config view.
function __shape(data, view) {
  if (!view) return 'null';
  var tables = {}, cells = {};
  (view.tables || []).forEach(function (t) {
    var cols = (view.tableColumns && view.tableColumns[t]) || view.columns || [];
    tables[t] = cols.map(function (c) { return { key: c.key, label: c.label, money: !!c.money, count: !!c.count, status: !!c.status, pct: !!c.pct, signed: !!c.signed,
      qty: !!c.qty, components: !!c.components, total: c.total == null ? null : c.total, made: typeof c.get === 'function' }; });
    var made = cols.filter(function (c) { return typeof c.get === 'function'; });
    if (made.length) cells[t] = ((data.sections || {})[t] || []).map(function (r) { var o = {};
      made.forEach(function (c) { var v = c.get(r, data); o[c.key] = (v == null || typeof v === 'object') ? null : v; }); return o; });
  });
  return JSON.stringify({ hero: !!view.hero, bridge: !!view.bridge, sources: view.sources || [], tiles: view.tiles || [], tables: view.tables || [],
    titles: view.titles || {}, columns: tables, cells: cells, links: view.tableLinks || [] });
}
function sitepeView(text) { var data = JSON.parse(text); return __shape(data, __views.registerView(data)); }
// Salary Reports (S01-S07, CTC01-03): the website picks the view by the report's code (SalaryReportView).
function sitepeSalaryView(code, text) { var data = JSON.parse(text), views = __req('components/salary/salaryReportConfig').SALARY_REPORT_VIEWS;
  return data.sections && views[code] ? __shape(data, views[code]) : 'null'; }
`;
fs.writeFileSync(OUT, out);
console.log('wrote', OUT, out.length);
