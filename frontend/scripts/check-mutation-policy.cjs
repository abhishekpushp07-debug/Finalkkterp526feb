// Read-only review: flag local UI policies whose same-file handler can mutate.
const fs=require('fs'),path=require('path'),parser=require('@babel/parser');
const manifest=require('../src/services/controlPolicyManifest.json');
const root=path.resolve(__dirname,'../src');
const byFile={};
for(const [key,r] of Object.entries(manifest)) if(['local','navigate'].includes(r.action)) (byFile[r.file]??=[]).push({key,...r});
function walk(n,fn){if(!n||typeof n!=='object')return;fn(n);for(const [k,v]of Object.entries(n)){if(['loc','comments','tokens'].includes(k))continue;if(Array.isArray(v))v.forEach(x=>walk(x,fn));else if(v&&typeof v==='object')walk(v,fn);}}
for(const [file,controls]of Object.entries(byFile)){
 if(!fs.existsSync(path.join(root,file))){console.error('stale manifest entries (file deleted): '+file);continue;}
 const src=fs.readFileSync(path.join(root,file),'utf8');
 const ast=parser.parse(src,{sourceType:'module',plugins:['jsx','typescript']});
 const functions={};
 walk(ast,n=>{if(n.type==='FunctionDeclaration'&&n.id)functions[n.id.name]=n.body;if(n.type==='VariableDeclarator'&&['ArrowFunctionExpression','FunctionExpression'].includes(n.init?.type))functions[n.id.name]=n.init.body;});
 function writes(node,seen=new Set()){
  const found=[];
  walk(node,n=>{if(n.type!=='CallExpression')return;const c=n.callee;
   if(c.type==='MemberExpression'&&['post','put','patch','delete','create','update','remove','approve','reject','reverse','close','settle','runPayroll','reconcile','save','convert'].includes(c.property?.name))found.push(src.slice(n.start,Math.min(n.end,n.start+160)));
   if(c.type==='Identifier'&&functions[c.name]&&!seen.has(c.name)){seen.add(c.name);found.push(...writes(functions[c.name],seen));}
  });return [...new Set(found)];
 }
 for(const c of controls){
  const names=[...c.code.matchAll(/\b[A-Za-z_$][\w$]*\b/g)].map(m=>m[0]);
  const findings=[...new Set(names.flatMap(n=>functions[n]?writes(functions[n],new Set([n])):[]))];
  if(findings.length)console.log(JSON.stringify({file,line:c.line,key:c.key,action:c.action,control:c.code,findings}));
 }
}