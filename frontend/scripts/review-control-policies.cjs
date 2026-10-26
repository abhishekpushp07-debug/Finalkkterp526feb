// One-time migration classifier. Its frozen output is reviewed/used by the
// compiler; no labels, icons or handler names are interpreted in the browser.
const fs = require('fs');
const rows = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const records = {};
const masters = {UnitsTab:'masters.unit',ItemCategoriesTab:'masters.item_category',ExpenseCategoriesTab:'masters.expense_category',VehiclesTab:'masters.vehicle',LabourCategoriesTab:'masters.labour_category',EquipmentTab:'masters.equipment',HSNCodesTab:'masters.hsn_code',ItemUnitMappingsTab:'masters.item_unit_mapping',ItemSupplierMappingsTab:'masters.item_supplier_mapping'};
const commands = {
  create:'create',handleCreate:'create',handleCreateSubmit:'create',openCreate:'create',openNewDialog:'create',
  runPayroll:'create',handleDisburse:'create',handlePay:'create',openPay:'create',handleAddMaterial:'create',handleAddStage:'create',addItem:'create',addPrereq:'create',addBoq:'create',saveTemplate:'create',applyTemplate:'create',refreshAchieved:'create',handleRecalculate:'edit',
  handleSave:'write',save:'write',submit:'write',handleSubmit:'write',onSubmit:'write',commit:'edit',start:'edit',handleOverride:'edit',saveConfig:'edit',reconcile:'create',updateStatus:'edit',togglePrereq:'edit',lockBoq:'edit',unlockBoq:'edit',handleLifecycleChange:'edit',cancelDeal:'edit',
  handleDelete:'delete',deleteItem:'delete',deleteBoq:'delete',deletePrereq:'delete',handleDeleteStage:'delete',removeRole:'delete',rollback:'edit',runSeed:'create',triggerRun:'create',
  handleApprove:'approve',handleReject:'approve',openApproveDialog:'approve',checkExpense:'approve',decide:'approve',handleAction:'approve',
  openEdit:'edit',openEditDialog:'edit',openEditProject:'edit',openEditSite:'edit',openConversion:'convert',
  handleCSV:'export',csv:'export',download:'export',handleExport:'export',handleExportPdf:'export',handleExportCSV:'export',onPDF:'export',onExcel:'export',
  settle:'create',onReverse:'edit',handleRemove:'delete',createTicket:'create',sendReply:'create',
};
function decision(r) {
  const code=r.code, file=r.file, owner=r.owner;
  const resource=masters[owner];
  const result=action=>({action,...(resource?{resource}:{})});
  if(r.explicit)return {action:'explicit'};
  if(code==='SUBMIT')return result('submit');
  // These handlers only update an unsaved form/filter or resolve its GET options;
  // saving is separately guarded on the actual submit/commit command.
  if(/\b(handleLineChange|handleBillTypeChange|updatePricing|handleTypeChange|handlePartyChange|handleStaffChange|updateAlloc|updateLine|handleSiteChange|onPartyChange)\b/.test(code)||/\bset\(/.test(code))return result('local');
  if(file==='components/SavedFilters.js')return result('local');
  if(file.includes('debug/')||file.includes('CeoLayout'))return result('local');
  if(/navigate\(/.test(code)) {
    const match=code.match(/navigate\((['"`])([^]*?)\1\)/);
    return {action:'navigate',...(match?{destination:match[2]}:{})};
  }
  if(file==='components/ReceiptAction.jsx')return /onSubmit/.test(code)?{action:'explicit-form'}:result('local');
  if(file==='components/loans/LoanAction.jsx')return /onSubmit/.test(code)?{action:'explicit-form'}:result('local');
  if(file==='components/BillLiabilityPanel.jsx') {
    if(/open\('reverse'/.test(code))return {permission:'operations.supplier_settlements.edit'};
    if(/open\('(release|remit)'/.test(code))return {permission:'operations.supplier_settlements.create'};
    if(/onSubmit/.test(code))return {action:'explicit-form'};
  }
  if(file==='components/ChallanConversionDialog.jsx'&&/onSubmit/.test(code))return {permission:'operations.challan.convert'};
  if(file==='components/TransferMovementDialog.jsx'&&/onSubmit/.test(code))return {permission:'operations.site_transfer.create'};
  if(file==='components/SupplierSettlementPanel.jsx'&&/onSubmit/.test(code))return {permission:'operations.supplier_settlements.create'};
  if(file==='components/AdvanceDialogs.js'&&/onSubmit/.test(code))return {permission:'finance.advance.create'};
  if(file==='components/SupportWidget.js'&&/(createTicket|sendReply)/.test(code))return {permission:'operations.support.create'};
  if(file==='components/AttachmentManager.js'&&/(fileRef|handleRemove)/.test(code))return {permission:code.includes('handleRemove')?'operations.upload.delete':'operations.upload.create'};
  if(file==='pages/GlobalAuditPage.jsx'||file==='pages/SourceReportsPage.jsx'&&/onSubmit/.test(code))return result('local');
  if(file==='pages/AccessControlPage.jsx') {
    if(code.includes('removeRole'))return {permission:'admin.access_control.delete'};
    if(code==='onClick={save}')return {permission:'admin.access_control.edit'};
    return result('local'); // Owner-only selection UI; writes have explicit keys.
  }
  if(file==='pages/DashboardPage.js'&&code.includes('toggleWidget'))return {permission:'operations.user.edit'};
  if(file==='pages/WP_OverviewPage.js'&&code==='onClick={action}')return result('create');
  if(file==='pages/BudgetPage.js'&&owner==='AddCategoryModal'&&/submit/.test(code))return result('create');
  if(file==='pages/BudgetPage.js'&&code==='onClick={onReset}')return result('edit');
  if(owner==='ReportExportBtn'||owner==='ExportBar')return result('export');
  if(file==='pages/SalaryEntryPage.js'&&code.includes('Blob('))return result('export');
  if(file==='pages/CheckingPage.js'&&code.includes('downloadPrivateFile'))return {permission:'operations.upload.view'};
  if(file==='pages/ReceiptDetailPage.jsx') {
    if(code.includes('setReview(true)'))return {permission:'workflow.checking.approve'};
    if(code.includes("kind: 'settle'"))return result('create');
    if(code.includes("kind: 'reverse'"))return result('edit');
  }
  if(/setConversionOpen\(true\)/.test(code))return result('convert');
  if(/setShow(PayForm|DisbForm)\(!/.test(code))return result('create');
  if(/setShowClose\(/.test(code)&&!code.includes('(null)'))return result('edit');
  if(/setEditId\(/.test(code)&&!code.includes('(null)'))return result('edit');
  if(/setShow(NewTypeDialog|Charge|Form|Add|AddStage|Create|PayForm|DisbForm|Transfer|Expense|Receipt|Prereq|Boq|Save)\((true|[a-z]\.(id))\)/.test(code)||code.includes("setView('create')")||code.includes('resetProjectForm()')||code.includes('resetSiteForm()')) {
    if(code.includes('resetProjectForm'))return {permission:'masters.project.create'};
    if(code.includes('resetSiteForm'))return {permission:'masters.site.create'};
    if(code.includes('setShowNewTypeDialog'))return {permission:'masters.party_type.create'};
    return result('create');
  }
  if(/setShowConfig\(true\)|setShowReconcile\([^n]|setShowApply\(t.id\)/.test(code))return result(code.includes('Config')?'edit':'create');
  if(code.includes('setForm({')&&code.includes('setDialogOpen(true)'))return result('create');
  if(file==='pages/PartiesPage.js'&&code.includes('handleCreateType'))return {permission:'masters.party_type.create'};
  if(file==='pages/PaymentFormPage.js'&&code.includes('handleCreateNewType'))return {permission:'masters.payment_type.create'};
  if(file==='pages/ProjectsSitesPage.js'&&/onSubmit/.test(code))return {action:'explicit-form'};
  if(code.includes("act('approve')")||code.includes("act('quick-complete')"))return result('approve');
  if(code.includes("act('close')"))return result('edit');
  if(code.includes("act('dispatch')")||code.includes('setMovement('))return result('create');
  if(code.includes('loanAPI.refreshSchedule'))return {permission:'finance.loan.edit'};
  for(const [name,action] of Object.entries(commands))if(new RegExp(`\\b${name}\\b`).test(code))return result(action);
  if(code.includes('onConfirm'))return result('create');
  if(/\b(set[A-Z]\w*|load[A-Z]?\w*|fetch[A-Z]\w*|toggle\w*|select\w*|onClose|onBack|onApply|onReset|onChange|onSelect|onClick|onRowClick|onDrill|handleOpen|handleClose|handleClear|handleSelect|handleItemSelect|clear\w*|resetFilters|applyFilters|applyPreset|addLine|removeLine|addAlloc|removeAlloc|removeFile|retrySession|logout|handleLogout|refresh|goBack|cancel|downloadPrivateFile|handleBack|openDetail|showHistory|viewReport|loadDetail)\b/.test(code)||code.includes('stopPropagation')||code.includes('window.location.reload')||code.includes('current?.click')||code.includes('p.fn')||code.includes('btn.fn'))return result('local');
  return {action:'UNREVIEWED'};
}
for(const r of rows){const value=decision(r); records[r.key]={...value,file:r.file,owner:r.owner,line:r.line,code:r.code};}
fs.writeFileSync(process.argv[3],JSON.stringify(records,null,2)+'\n');
const pending=Object.entries(records).filter(([,v])=>v.action==='UNREVIEWED');
console.log('DECISIONS',Object.keys(records).length,'PENDING',pending.length);
for(const [k,v] of pending)console.log(k,v.line,v.code);