// Build-time binding to reviewed source identities. No text/icon heuristics in DOM.
const path = require('path'), crypto = require('crypto');
const manifest = require('../src/services/controlPolicyManifest.json');
module.exports = function({ types: t }) {
  return { visitor: {
    Program: { enter(program, state) { state.scopedUsed = false; }, exit(program, state) {
      if(state.scopedUsed)program.unshiftContainer('body', t.importDeclaration([
        t.importSpecifier(t.identifier('_ScopedControl'), t.identifier('ScopedControl'))
      ], t.stringLiteral('@/components/access/ScopedControl')));
    } },
    JSXElement(nodePath, state) {
      const opening = nodePath.node.openingElement;
      if(opening._scopeProcessed)return;
      const filename=state.file.opts.filename;
      const file=path.relative(path.resolve(__dirname,'../src'),filename).replaceAll('\\','/');
      if(!/^(pages|components)\//.test(file)||/^(components\/ui\/|components\/access\/|pages\/Ceo|pages\/(Login|CompanySignup|EmployeeSignup)|pages\/UnknownRoute)/.test(file))return;
      const attrs=opening.attributes.filter(a=>a.type==='JSXAttribute');
      const events=attrs.filter(a=>['onClick','onSubmit','onSelect','onChange','onValueChange','onCheckedChange','onBlur','onKeyDown'].includes(a.name.name));
      const submit=attrs.some(a=>a.name.name==='type'&&a.value?.value==='submit');
      const navigation=attrs.find(a=>['to','href'].includes(a.name.name));
      const inputTag=opening.name.type==='JSXIdentifier'&&['input','Input','select','textarea','Textarea','SelectTrigger','TabsTrigger','Checkbox','Switch','DialogContent','AlertDialogContent'].includes(opening.name.name);
      if(!events.length&&!submit&&!navigation&&!inputTag)return;
      const source=state.file.code;
      const code=events.map(a=>`${a.name.name}=${source.slice(a.value?.start,a.value?.end)}`).join('|')||'SUBMIT';
      let owner='';
      let parent=nodePath.parentPath;
      while(parent){
        if(parent.isFunctionDeclaration()){owner=parent.node.id?.name||'';break;}
        if(parent.isVariableDeclarator()&&['ArrowFunctionExpression','FunctionExpression'].includes(parent.node.init?.type)){owner=parent.node.id?.name||'';break;}
        parent=parent.parentPath;
      }
      const tag=source.slice(opening.name.start,opening.name.end);
      // Already enforces its explicit resource/action. Double wrapping consumes
      // those props before the inner control can resolve its permission.
      if(tag==='ScopedControl')return;
      const key=`${file}:${owner}:${tag}:${crypto.createHash('sha256').update(code.replace(/\s+/g,' ')).digest('hex').slice(0,12)}`;
      const record=!events.length&&!submit ? {action:navigation?'navigate':'local'} : manifest[key];
      if(!record||record.action==='UNREVIEWED')throw nodePath.buildCodeFrameError(`Action policy review required: ${key}`);
      const decision=Object.fromEntries(Object.entries(record).filter(([k])=>['action','permission','resource','destination'].includes(k)));
      decision.testId=`${path.basename(file).replace(/\.(js|jsx|tsx)$/,'').replace(/[A-Z]/g,c=>'-'+c.toLowerCase()).replace(/^-/,'')}-${decision.action||'action'}-${key.slice(-12)}`;
      // Dynamic navigation is checked using the actual destination value, not
      // guessed from callback names. Never lift expressions using event params.
      if (decision.action === 'navigate') {
        const event = events.find(a => a.name.name === 'onClick');
        const fn = event?.value?.expression;
        if (fn?.type === 'ArrowFunctionExpression' && fn.params.length === 0) {
          const call = fn.body.type === 'CallExpression' ? fn.body :
            fn.body.body?.find(s => s.type === 'ExpressionStatement' && s.expression.callee?.name === 'navigate')?.expression;
          if (call?.callee?.name === 'navigate' && call.arguments.length && call.arguments[0].type !== 'SpreadElement')
            opening.attributes.push(t.jsxAttribute(t.jsxIdentifier('navigationTarget'), t.jsxExpressionContainer(t.cloneNode(call.arguments[0], true))));
        }
      }
      const original=opening.name;
      const asExpr=original.type==='JSXIdentifier'&&/^[a-z]/.test(original.name)?t.stringLiteral(original.name):
        original.type==='JSXIdentifier'?t.identifier(original.name):t.memberExpression(t.identifier(original.object.name),t.identifier(original.property.name));
      opening.name=t.jsxIdentifier('_ScopedControl');
      if(nodePath.node.closingElement)nodePath.node.closingElement.name=t.jsxIdentifier('_ScopedControl');
      opening.attributes.push(t.jsxAttribute(t.jsxIdentifier('as'),t.jsxExpressionContainer(asExpr)));
      opening.attributes.push(t.jsxAttribute(t.jsxIdentifier('policy'),t.jsxExpressionContainer(t.valueToNode(decision))));
      opening._scopeProcessed=true;state.scopedUsed=true;
    }
  }};
};