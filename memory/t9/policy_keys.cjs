// Lists the explicit-access keys (plugins/explicit-access-plugin.cjs) of the given files that the manifest does not have yet.
// node /app/memory/t9/policy_keys.cjs src/pages/AccountPage.jsx ...   (run in /app/frontend)
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const parser = require('@babel/parser'), traverse = require('@babel/traverse').default;
const manifest = require('/app/frontend/src/services/controlPolicyManifest.json');
const EVENTS = ['onClick', 'onSubmit', 'onSelect', 'onChange', 'onValueChange', 'onCheckedChange', 'onBlur', 'onKeyDown'];
const INPUTS = ['input', 'Input', 'select', 'textarea', 'Textarea', 'SelectTrigger', 'TabsTrigger', 'Checkbox', 'Switch', 'DialogContent', 'AlertDialogContent'];
for (const rel of process.argv.slice(2)) {
  const source = fs.readFileSync(rel, 'utf8');
  const file = path.relative(path.resolve('src'), path.resolve(rel)).replaceAll('\\', '/');
  const ast = parser.parse(source, { sourceType: 'module', plugins: ['jsx'] });
  traverse(ast, { JSXElement(p) {
    const opening = p.node.openingElement;
    const attrs = opening.attributes.filter(a => a.type === 'JSXAttribute');
    const events = attrs.filter(a => EVENTS.includes(a.name.name));
    const submit = attrs.some(a => a.name.name === 'type' && a.value?.value === 'submit');
    const navigation = attrs.find(a => ['to', 'href'].includes(a.name.name));
    const inputTag = opening.name.type === 'JSXIdentifier' && INPUTS.includes(opening.name.name);
    if (!events.length && !submit && !navigation && !inputTag) return;
    if (!events.length && !submit) return;   // navigate / local: no record needed
    const code = events.map(a => `${a.name.name}=${source.slice(a.value?.start, a.value?.end)}`).join('|') || 'SUBMIT';
    let owner = '', parent = p.parentPath;
    while (parent) {
      if (parent.isFunctionDeclaration()) { owner = parent.node.id?.name || ''; break; }
      if (parent.isVariableDeclarator() && ['ArrowFunctionExpression', 'FunctionExpression'].includes(parent.node.init?.type)) { owner = parent.node.id?.name || ''; break; }
      parent = parent.parentPath;
    }
    const tag = source.slice(opening.name.start, opening.name.end);
    if (tag === 'ScopedControl') return;
    const key = `${file}:${owner}:${tag}:${crypto.createHash('sha256').update(code.replace(/\s+/g, ' ')).digest('hex').slice(0, 12)}`;
    if (!manifest[key]) console.log(JSON.stringify({ key, file, owner, line: opening.loc.start.line, code }));
  } });
}
