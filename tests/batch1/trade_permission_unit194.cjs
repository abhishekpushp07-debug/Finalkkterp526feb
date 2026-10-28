// SYNTHETIC pure allowedControl/canPermission; no users/grants/API writes.
const fs=require('fs'),path=require('path'),vm=require('vm');
const req=require('module').createRequire('/app/frontend/package.json');
const babel=req('@babel/core'),cache={};
function load(file){
 if(cache[file])return cache[file];
 const module={exports:{}};cache[file]=module.exports;
 const code=babel.transformSync(fs.readFileSync(file,'utf8'),{configFile:false,babelrc:false,plugins:[req.resolve('@babel/plugin-transform-react-jsx'),req.resolve('@babel/plugin-transform-modules-commonjs')]}).code;
 function local(name){
  if(!name.startsWith('.'))return req(name);
  let next=path.resolve(path.dirname(file),name);
  if(!path.extname(next))next+=fs.existsSync(next+'.js')?'.js':'.jsx';
  return load(next);
 }
 vm.runInNewContext(code,{require:local,module,exports:module.exports},{filename:file});return module.exports;
}
const {allowedControl}=load('/app/frontend/src/components/access/ScopedControl.jsx');
const policy={action:'edit',permission:'operations.supplier_settlements.edit'};
const result=[[],['operations.supplier_settlements.edit'],['operations.supplier_settlements.create'],['finance.payment.edit'],['payment_edit']].map(keys=>allowedControl({user:{permission_keys:keys},pathname:'/payments/UNIT'},policy,{'data-testid':'settlement-form'},null));
console.log(JSON.stringify(result));