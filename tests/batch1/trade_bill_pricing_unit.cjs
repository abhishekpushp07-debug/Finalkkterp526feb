// Production pricing function unit harness; upload transport is SIMULATED, never a live upload.
const fs = require('fs');
const vm = require('vm');
const {createRequire} = require('module');
const req = createRequire('/app/frontend/package.json');
const babel = req('@babel/core');
const input = JSON.parse(fs.readFileSync(0,'utf8'));
if (input.mode === 'pricing') {
  const file='/app/frontend/src/components/ledger/billPricing.js';
  const code=babel.transformSync(fs.readFileSync(file,'utf8'),{configFile:false,babelrc:false,plugins:[req.resolve('@babel/plugin-transform-modules-commonjs')]}).code;
  const sandbox={require:req,exports:{}};vm.runInNewContext(code,sandbox,{filename:file});
  console.log(JSON.stringify({lines:input.form.line_items.map(sandbox.exports.priceBillLine),totals:sandbox.exports.priceBill(input.form)}));
} else {
  const file='/app/frontend/src/components/PreSubmitAttachments.js';
  const source=fs.readFileSync(file,'utf8');
  const code=source.slice(source.indexOf('export const uploadQueuedFiles ='),source.indexOf('export default PreSubmitAttachments;')).replace('export const','const')+'\nresult = uploadQueuedFiles;';
  const sandbox={process:{env:{REACT_APP_BACKEND_URL:input.base_url}},localStorage:{getItem:()=> 'SIMULATED_UNIT_TOKEN'},FormData:class{append(){}},fetch:async()=>({ok:false,status:503}),result:null};
  vm.runInNewContext(code,sandbox,{filename:file});
  sandbox.result('payments','SIMULATED_NOT_A_SOURCE',[{}]).then(r=>console.log(JSON.stringify({label:'SIMULATED',...r})));
}