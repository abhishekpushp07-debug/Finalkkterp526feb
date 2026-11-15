const babel = require('@babel/core'), path = require('path'), crypto = require('crypto'), fs = require('fs');
const src = path.resolve('src');
const manifest = require(path.resolve('src/services/controlPolicyManifest.json'));
for (const rel of process.argv.slice(2)) {
  const code = fs.readFileSync(path.join(src, rel), 'utf8');
  const ast = babel.parseSync(code, { filename: path.join(src, rel), presets: [require.resolve('@babel/preset-react')], sourceType: 'module' });
  babel.traverse(ast, { JSXOpeningElement(p) {
    const attrs = p.node.attributes.filter(a => a.type === 'JSXAttribute');
    const events = attrs.filter(a => ['onClick','onSubmit','onSelect','onChange','onValueChange','onCheckedChange','onBlur','onKeyDown'].includes(a.name.name));
    const submit = attrs.some(a => a.name.name === 'type' && a.value?.value === 'submit');
    if (!events.length && !submit) return;
    const c = events.map(a => `${a.name.name}=${code.slice(a.value?.start, a.value?.end)}`).join('|') || 'SUBMIT';
    let owner = '', parent = p.parentPath;
    while (parent) { if (parent.isFunctionDeclaration()) { owner = parent.node.id?.name || ''; break; }
      if (parent.isVariableDeclarator() && ['ArrowFunctionExpression','FunctionExpression'].includes(parent.node.init?.type)) { owner = parent.node.id?.name || ''; break; }
      parent = parent.parentPath; }
    const tag = code.slice(p.node.name.start, p.node.name.end);
    if (tag === 'ScopedControl') return;
    const key = `${rel}:${owner}:${tag}:${crypto.createHash('sha256').update(c.replace(/\s+/g,' ')).digest('hex').slice(0,12)}`;
    if (!manifest[key]) console.log(JSON.stringify({ key, line: p.node.loc.start.line, code: c }));
  } });
}
