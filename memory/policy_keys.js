// Prints the control-policy key of every event-bearing JSX element of the given files (same rule as plugins/explicit-access-plugin.cjs).
const fs = require('fs'), path = require('path'), crypto = require('crypto');
const parser = require('/app/frontend/node_modules/@babel/parser');
const traverse = require('/app/frontend/node_modules/@babel/traverse').default;
const EVENTS = ['onClick', 'onSubmit', 'onSelect', 'onChange', 'onValueChange', 'onCheckedChange', 'onBlur', 'onKeyDown'];
for (const rel of process.argv.slice(2)) {
  const source = fs.readFileSync(path.join('/app/frontend/src', rel), 'utf8');
  const ast = parser.parse(source, { sourceType: 'module', plugins: ['jsx'] });
  traverse(ast, { JSXElement(p) {
    const o = p.node.openingElement;
    const attrs = o.attributes.filter(a => a.type === 'JSXAttribute');
    const events = attrs.filter(a => EVENTS.includes(a.name.name));
    const submit = attrs.some(a => a.name.name === 'type' && a.value?.value === 'submit');
    if (!events.length && !submit) return;
    const code = events.map(a => `${a.name.name}=${source.slice(a.value?.start, a.value?.end)}`).join('|') || 'SUBMIT';
    let owner = '', parent = p.parentPath;
    while (parent) {
      if (parent.isFunctionDeclaration()) { owner = parent.node.id?.name || ''; break; }
      if (parent.isVariableDeclarator() && ['ArrowFunctionExpression', 'FunctionExpression'].includes(parent.node.init?.type)) { owner = parent.node.id?.name || ''; break; }
      parent = parent.parentPath;
    }
    const tag = source.slice(o.name.start, o.name.end);
    if (tag === 'ScopedControl') return;
    const key = `${rel}:${owner}:${tag}:${crypto.createHash('sha256').update(code.replace(/\s+/g, ' ')).digest('hex').slice(0, 12)}`;
    console.log(JSON.stringify({ key, file: rel, owner, line: o.loc.start.line, code: code.slice(0, 200) }));
  } });
}
