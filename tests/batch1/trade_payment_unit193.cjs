// Production helper and exact currency UNIT runner; no financial requests.
const fs=require('fs'),vm=require('vm');
const req=require('module').createRequire('/app/frontend/package.json');
const babel=req('@babel/core');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const file=input.mode==='money'?'/app/frontend/src/components/ledger/ledgerFormat.js':'/app/frontend/src/components/ledger/tradePaymentType.js';
const code=babel.transformSync(fs.readFileSync(file,'utf8'),{configFile:false,babelrc:false,plugins:[req.resolve('@babel/plugin-transform-modules-commonjs')]}).code;
const sandbox={require:req,exports:{}};vm.runInNewContext(code,sandbox,{filename:file});
console.log(JSON.stringify(input.mode==='money'?input.values.map(sandbox.exports.formatLedgerMoney):sandbox.exports.tradePaymentType(input.types,input.party)));