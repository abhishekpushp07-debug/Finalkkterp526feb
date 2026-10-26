/* Static inventory only: selectors/metadata are not proof of authorization. */
const fs = require('fs');
const path = require('path');
const parser = require('@babel/parser');
const root = path.resolve(__dirname, '../src');
const rows = [];
const interactive = new Set(['button', 'Button', 'a', 'Link', 'NavLink', 'Input', 'input', 'select', 'textarea', 'SelectTrigger', 'TabsTrigger', 'DropdownMenuItem', 'Checkbox', 'Switch']);
function visit(node, file) {
  if (!node || typeof node !== 'object') return;
  if (node.type === 'JSXOpeningElement' && interactive.has(node.name?.name)) {
    const attrs = new Map(node.attributes.filter(a => a.type === 'JSXAttribute').map(a => [a.name.name, a.value]));
    rows.push({ file: path.relative(root, file), line: node.loc.start.line, tag: node.name.name,
      test_id: attrs.get('data-testid')?.value || (attrs.has('data-testid') ? '[dynamic]' : null),
      explicit_policy: attrs.has('data-access-permission') || attrs.has('data-access-action'),
      status: 'inventory_only_not_runtime_acceptance' });
  }
  for (const [key, value] of Object.entries(node)) {
    if (['loc', 'start', 'end', 'comments', 'tokens'].includes(key)) continue;
    if (Array.isArray(value)) value.forEach(child => visit(child, file));
    else if (value && typeof value === 'object') visit(value, file);
  }
}
function scan(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, entry.name);
    if (entry.isDirectory()) scan(file);
    else if (/\.(js|jsx|tsx)$/.test(file)) visit(parser.parse(fs.readFileSync(file, 'utf8'), { sourceType: 'unambiguous', plugins: ['jsx', 'typescript'] }), file);
  }
}
scan(root);
const summary = { controls: rows.length, without_test_id: rows.filter(r => !r.test_id).length,
  explicit_attribute: rows.filter(r => r.explicit_policy).length,
  note: 'Mapped controlPolicies, route gates and parent gates require separate runtime checks. Missing metadata is a review candidate, not proof of a bypass.' };
const output = process.argv[2];
if (!output) throw new Error('Supply an output JSON path');
fs.writeFileSync(output, JSON.stringify({ summary, controls: rows }, null, 2) + '\n');
console.log(JSON.stringify(summary));