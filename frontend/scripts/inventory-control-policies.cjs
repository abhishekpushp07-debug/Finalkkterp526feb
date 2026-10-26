// Produces review candidates; it does NOT authorize controls or modify source.
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const parser = require('@babel/parser');
const root = path.resolve(__dirname, '../src');
const events = ['onClick', 'onSubmit', 'onSelect', 'onChange', 'onValueChange', 'onCheckedChange', 'onBlur', 'onKeyDown'];
const excluded = f => /^(components\/ui\/|components\/access\/|pages\/Ceo|pages\/(Login|CompanySignup|EmployeeSignup)|pages\/UnknownRoute)/.test(f);
const list = [];
function scan(file) {
  const name = path.relative(root, file).replaceAll('\\', '/');
  if (excluded(name)) return;
  const src = fs.readFileSync(file, 'utf8');
  const ast = parser.parse(src, { sourceType: 'module', plugins: ['jsx', 'typescript'] });
  function visit(n, owner = '') {
    if (!n || typeof n !== 'object') return;
    if (n.type === 'FunctionDeclaration') owner = n.id?.name || owner;
    if (n.type === 'VariableDeclarator' && ['ArrowFunctionExpression', 'FunctionExpression'].includes(n.init?.type)) owner = n.id?.name || owner;
    if (n.type === 'JSXOpeningElement') {
      const attrs = n.attributes.filter(a => a.type === 'JSXAttribute');
      const ev = attrs.filter(a => events.includes(a.name.name));
      const submit = attrs.some(a => a.name.name === 'type' && a.value?.value === 'submit');
      if (ev.length || submit) {
        const code = ev.map(a => `${a.name.name}=${src.slice(a.value?.start, a.value?.end)}`).join('|') || 'SUBMIT';
        const tag = src.slice(n.name.start, n.name.end);
        const key = `${name}:${owner}:${tag}:${crypto.createHash('sha256').update(code.replace(/\s+/g, ' ')).digest('hex').slice(0, 12)}`;
        list.push({ key, file: name, owner, tag, line: n.loc.start.line, code,
          explicit: attrs.some(a => ['data-access-permission', 'data-access-action'].includes(a.name.name)) });
      }
    }
    for (const [key, value] of Object.entries(n)) {
      if (['loc', 'comments', 'tokens'].includes(key)) continue;
      if (Array.isArray(value)) value.forEach(child => visit(child, owner));
      else if (value && typeof value === 'object') visit(value, owner);
    }
  }
  visit(ast);
}
function directory(dir) {
  for (const item of fs.readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, item.name);
    if (item.isDirectory()) directory(file); else if (/\.(js|jsx|tsx)$/.test(file)) scan(file);
  }
}
directory(path.join(root, 'pages')); directory(path.join(root, 'components'));
fs.writeFileSync(process.argv[2], JSON.stringify(list, null, 2) + '\n');
console.log(`Review candidates: ${list.length}`);