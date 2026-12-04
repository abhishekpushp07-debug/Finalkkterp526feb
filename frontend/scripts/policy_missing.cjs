// List the action-policy keys of a source file that the manifest does not have yet (same hashing as plugins/explicit-access-plugin.cjs).
// node scripts/policy_missing.cjs src/components/x/File.jsx
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const parser = require('@babel/parser');
const traverse = require('@babel/traverse').default;

const manifest = require('../src/services/controlPolicyManifest.json');
const EVENTS = ['onClick', 'onSubmit', 'onSelect', 'onChange', 'onValueChange', 'onCheckedChange', 'onBlur', 'onKeyDown'];
const INPUTS = ['input', 'Input', 'select', 'textarea', 'Textarea', 'SelectTrigger', 'TabsTrigger', 'Checkbox', 'Switch', 'DialogContent', 'AlertDialogContent'];

for (const arg of process.argv.slice(2)) {
  const filename = path.resolve(arg);
  const file = path.relative(path.resolve(__dirname, '../src'), filename).replaceAll('\\', '/');
  const source = fs.readFileSync(filename, 'utf8');
  const ast = parser.parse(source, { sourceType: 'module', plugins: ['jsx'] });
  traverse(ast, {
    JSXElement(nodePath) {
      const opening = nodePath.node.openingElement;
      const attrs = opening.attributes.filter(a => a.type === 'JSXAttribute');
      const events = attrs.filter(a => EVENTS.includes(a.name.name));
      const submit = attrs.some(a => a.name.name === 'type' && a.value?.value === 'submit');
      const navigation = attrs.find(a => ['to', 'href'].includes(a.name.name));
      const inputTag = opening.name.type === 'JSXIdentifier' && INPUTS.includes(opening.name.name);
      if (!events.length && !submit && !navigation && !inputTag) return;
      if (!events.length && !submit) return;
      const code = events.map(a => `${a.name.name}=${source.slice(a.value?.start, a.value?.end)}`).join('|') || 'SUBMIT';
      let owner = '';
      let parent = nodePath.parentPath;
      while (parent) {
        if (parent.isFunctionDeclaration()) { owner = parent.node.id?.name || ''; break; }
        if (parent.isVariableDeclarator() && ['ArrowFunctionExpression', 'FunctionExpression'].includes(parent.node.init?.type)) { owner = parent.node.id?.name || ''; break; }
        parent = parent.parentPath;
      }
      const tag = source.slice(opening.name.start, opening.name.end);
      if (tag === 'ScopedControl') return;
      const key = `${file}:${owner}:${tag}:${crypto.createHash('sha256').update(code.replace(/\s+/g, ' ')).digest('hex').slice(0, 12)}`;
      if (!manifest[key]) console.log(JSON.stringify({ key, file, owner, tag, line: opening.loc.start.line, code }));
    },
  });
}
