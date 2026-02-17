# CONSTRUCTION ERP — COMPLETE API REFERENCE
# Total: 359 endpoints, 55 request schemas

## CONNECTION
```
BASE_URL: https://erp-spacex-hardened.preview.emergentagent.com
SWAGGER: https://erp-spacex-hardened.preview.emergentagent.com/docs
OPENAPI: https://erp-spacex-hardened.preview.emergentagent.com/openapi.json
AUTH HEADER: Authorization: Bearer <token>
```

## TEST CREDENTIALS
```
POST /api/auth/login  Body: {"company_code":"3345","phone":"9876543210"}
Response: {"token":"eyJ...","user":{id,name,phone,is_owner,is_admin,permissions:[],assigned_site_ids:[]},"company":{id,name,code}}
```

## ALL ENDPOINTS

### Auth (19)
```
POST   /api/auth/login                                                    Body:LoginRequest
GET    /api/auth/me                                                      
POST   /api/auth/refresh                                                 
POST   /api/auth/signup/company                                           Body:CompanySignupRequest
POST   /api/auth/signup/employee                                          Body:EmployeeSignupRequest
GET    /api/designations                                                 
POST   /api/designations                                                  Body:DesignationRequest
PUT    /api/designations/{designation_id}                                designation_id:string(REQ) Body:DesignationRequest
GET    /api/permissions                                                  
GET    /api/saved-filters                                                page:str(opt)
POST   /api/saved-filters                                                 Body:SavedFilterRequest
DELETE /api/saved-filters/{filter_id}                                    filter_id:string(REQ)
GET    /api/user/widget-settings                                         
PUT    /api/user/widget-settings                                          Body:WidgetSettingsRequest
GET    /api/users                                                        status:str(opt)
POST   /api/users/approve                                                 Body:ApproveUserRequest
GET    /api/users/pending                                                
PUT    /api/users/{user_id}                                              user_id:string(REQ), designation_id:str(opt), status:str(opt)
POST   /api/users/{user_id}/reject                                       user_id:string(REQ)
```

### Backup & Restore (6)
```
GET    /api/admin/backups                                                
POST   /api/admin/backups/cleanup                                        
POST   /api/admin/backups/restore                                         Body:RestoreRequest
POST   /api/admin/backups/restore-yesterday                               Body:RunBackupRequest
POST   /api/admin/backups/run                                             Body:RunBackupRequest
POST   /api/admin/backups/wipe                                            Body:WipeRequest
```

### Dashboard (3)
```
GET    /api/dashboard/analytics                                          site_ids:str(opt), from_date:str(opt), to_date:str(opt), party_types:str(opt), bill_types:str(opt), checked_status:str(opt)
GET    /api/dashboard/recent-activity                                    limit:integer(opt)
GET    /api/dashboard/stats                                              site_ids:str(opt), from_date:str(opt), to_date:str(opt)
```

### Detailed Reports (7)
```
GET    /api/detailed-reports/bills                                       sites:str(opt), parties:str(opt), checked:str(opt), bill_type:str(opt), date_from:str(opt), date_to:str(opt), page:integer(opt), limit:integer(opt)
GET    /api/detailed-reports/catalog                                     
GET    /api/detailed-reports/challans                                    sites:str(opt), parties:str(opt), checked:str(opt), date_from:str(opt), date_to:str(opt), page:integer(opt), limit:integer(opt)
GET    /api/detailed-reports/expenses                                    sites:str(opt), parties:str(opt), checked:str(opt), category:str(opt), date_from:str(opt), date_to:str(opt), page:integer(opt), limit:integer(opt)
GET    /api/detailed-reports/inventory-transactions                      sites:str(opt), txn_type:str(opt), checked:str(opt), date_from:str(opt), date_to:str(opt), page:integer(opt), limit:integer(opt)
GET    /api/detailed-reports/payments                                    sites:str(opt), parties:str(opt), checked:str(opt), payment_type:str(opt), date_from:str(opt), date_to:str(opt), page:integer(opt), limit:integer(opt)
GET    /api/detailed-reports/receipts                                    sites:str(opt), checked:str(opt), date_from:str(opt), date_to:str(opt), page:integer(opt), limit:integer(opt)
```

### Expense Reports (11)
```
GET    /api/expense-reports/budget-vs-actual                             date_from:str(opt), date_to:str(opt)
GET    /api/expense-reports/by-category                                  sites:str(opt), date_from:str(opt), date_to:str(opt), checked:str(opt)
GET    /api/expense-reports/by-party                                     sites:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/expense-reports/by-site                                      date_from:str(opt), date_to:str(opt), checked:str(opt)
GET    /api/expense-reports/cash-vs-accrual                              sites:str(opt), date_from:str(opt), date_to:str(opt), checked:str(opt)
GET    /api/expense-reports/catalog                                      
GET    /api/expense-reports/checking-status                              sites:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/expense-reports/daily                                        sites:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/expense-reports/monthly-trend                                sites:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/expense-reports/summary                                      sites:str(opt), date_from:str(opt), date_to:str(opt), checked:str(opt)
GET    /api/expense-reports/top-expenses                                 sites:str(opt), date_from:str(opt), date_to:str(opt), limit:integer(opt)
```

### Export (1)
```
POST   /api/export/report                                                 Body:ExportRequest
```

### FD & BG (10)
```
GET    /api/fd-bg/bg                                                     site_id:str(opt), status:str(opt), bank_account_id:str(opt), linked_fd_id:str(opt), date_from:str(opt), date_to:str(opt)
POST   /api/fd-bg/bg                                                      Body:BGCreate
GET    /api/fd-bg/bg/{bg_id}                                             bg_id:string(REQ)
GET    /api/fd-bg/bg/{bg_id}/charges                                     bg_id:string(REQ)
POST   /api/fd-bg/bg/{bg_id}/charges                                     bg_id:string(REQ) Body:BGChargeCreate
POST   /api/fd-bg/bg/{bg_id}/close                                       bg_id:string(REQ)
GET    /api/fd-bg/fd                                                     site_id:str(opt), status:str(opt), bank_account_id:str(opt), date_from:str(opt), date_to:str(opt)
POST   /api/fd-bg/fd                                                      Body:FDCreate
GET    /api/fd-bg/fd/{fd_id}                                             fd_id:string(REQ)
POST   /api/fd-bg/fd/{fd_id}/close                                       fd_id:string(REQ) Body:FDClose
```

### FD & BG Reports (7)
```
GET    /api/fd-bg-reports/bg-charges                                     site_ids:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/fd-bg-reports/bg-summary                                     site_ids:str(opt), bank_ids:str(opt), status:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/fd-bg-reports/catalog                                        
GET    /api/fd-bg-reports/fd-bg-linked                                   site_ids:str(opt)
GET    /api/fd-bg-reports/fd-ledger                                      site_ids:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/fd-bg-reports/fd-maturity                                    site_ids:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/fd-bg-reports/fd-summary                                     site_ids:str(opt), bank_ids:str(opt), status:str(opt), date_from:str(opt), date_to:str(opt)
```

### Finance (8)
```
GET    /api/audit-logs                                                   entity_type:str(opt), entity_id:str(opt), user_id:str(opt), from_date:str(opt), to_date:str(opt), page:integer(opt), limit:integer(opt)
GET    /api/loans                                                        status:str(opt)
POST   /api/loans                                                         Body:LoanRequest
GET    /api/loans/{loan_id}/interest-entries                             loan_id:string(REQ)
POST   /api/loans/{loan_id}/interest-entries                             loan_id:string(REQ) Body:InterestEntryRequest
GET    /api/staff-advances                                               staff_party_id:str(opt), status:str(opt)
POST   /api/staff-advances                                                Body:StaffAdvanceRequest
POST   /api/staff-advances/{advance_id}/settle                           advance_id:string(REQ) Body:SettlementRequest
```

### Inventory (13)
```
POST   /api/inventory/adjustment                                          Body:routers__inventory__AdjustmentRequest
POST   /api/inventory/consumption                                         Body:ConsumptionRequest
GET    /api/inventory/dashboard                                          site_id:str(opt)
POST   /api/inventory/grn                                                 Body:GRNRequest
GET    /api/inventory/reports/movement                                   site_id:str(opt), from_date:str(opt), to_date:str(opt)
GET    /api/inventory/reports/valuation                                  site_id:str(opt)
GET    /api/inventory/stock                                              site_id:str(opt), item_id:str(opt), category:str(opt), low_stock_only:boolean(opt)
GET    /api/inventory/stock-ledger/{item_id}                             item_id:string(REQ), site_id:str(opt), from_date:str(opt), to_date:str(opt)
PUT    /api/inventory/stock/{stock_id}/reorder                           stock_id:string(REQ), min_stock:number(opt), reorder_level:number(opt)
GET    /api/inventory/transactions                                       site_id:str(opt), txn_type:str(opt), checked_status:str(opt), from_date:str(opt), to_date:str(opt), page:integer(opt), limit:integer(opt)
POST   /api/inventory/transfer                                            Body:routers__inventory__TransferRequest
POST   /api/inventory/transfer/{transfer_id}/approve                     transfer_id:string(REQ)
GET    /api/inventory/transfers                                          status:str(opt)
```

### Inventory Reports (11)
```
GET    /api/inventory-reports/by-item                                    sites:str(opt)
GET    /api/inventory-reports/by-site                                    items:str(opt)
GET    /api/inventory-reports/catalog                                    
GET    /api/inventory-reports/consumption                                sites:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/inventory-reports/dead-stock                                 sites:str(opt), days:integer(opt)
GET    /api/inventory-reports/low-stock                                  sites:str(opt)
GET    /api/inventory-reports/movement                                   sites:str(opt), txn_types:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/inventory-reports/rate-history                               items:str(opt), parties:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/inventory-reports/supplier-purchase                          sites:str(opt), parties:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/inventory-reports/transfers                                  date_from:str(opt), date_to:str(opt)
GET    /api/inventory-reports/valuation                                  sites:str(opt), items:str(opt)
```

### Masters (42)
```
GET    /api/masters/cost-centers                                         site_id:str(opt)
POST   /api/masters/cost-centers                                          Body:CostCenterRequest
GET    /api/masters/departments                                          
POST   /api/masters/departments                                           Body:DepartmentRequest
GET    /api/masters/equipment                                            equipment_type:str(opt), site_id:str(opt)
POST   /api/masters/equipment                                             Body:EquipmentRequest
GET    /api/masters/expense-categories                                   
POST   /api/masters/expense-categories                                    Body:ExpenseCategoryRequest
PUT    /api/masters/expense-categories/{category_id}                     category_id:string(REQ) Body:ExpenseCategoryRequest
GET    /api/masters/hsn-codes                                            search:str(opt)
POST   /api/masters/hsn-codes                                             Body:HSNCodeRequest
GET    /api/masters/item-categories                                      parent_id:str(opt)
POST   /api/masters/item-categories                                       Body:ItemCategoryRequest
PUT    /api/masters/item-categories/{category_id}                        category_id:string(REQ) Body:ItemCategoryRequest
GET    /api/masters/item-supplier-mappings                               item_id:str(opt), supplier_id:str(opt)
POST   /api/masters/item-supplier-mappings                                Body:ItemSupplierMappingRequest
PUT    /api/masters/item-supplier-mappings/{mapping_id}                  mapping_id:string(REQ) Body:ItemSupplierMappingRequest
GET    /api/masters/item-unit-mappings                                   item_id:str(opt)
POST   /api/masters/item-unit-mappings                                    Body:ItemUnitMappingRequest
DELETE /api/masters/item-unit-mappings/{mapping_id}                      mapping_id:string(REQ)
GET    /api/masters/labour-categories                                    
POST   /api/masters/labour-categories                                     Body:LabourCategoryRequest
GET    /api/masters/rate-contracts                                       supplier_id:str(opt), item_id:str(opt), active_only:boolean(opt)
POST   /api/masters/rate-contracts                                        Body:RateContractRequest
GET    /api/masters/site-party-mappings                                  site_id:str(opt), party_id:str(opt), relationship:str(opt)
POST   /api/masters/site-party-mappings                                   Body:SitePartyMappingRequest
DELETE /api/masters/site-party-mappings/{mapping_id}                     mapping_id:string(REQ)
GET    /api/masters/smart/expense-categories                             search:str(opt)
GET    /api/masters/smart/items                                          search:str(opt), category_id:str(opt), supplier_id:str(opt), site_id:str(opt), limit:integer(opt)
GET    /api/masters/smart/parties                                        search:str(opt), party_type:str(opt), site_id:str(opt), limit:integer(opt)
GET    /api/masters/smart/rate                                           item_id:string(REQ), supplier_id:string(REQ), unit_id:str(opt)
GET    /api/masters/smart/suppliers                                      search:str(opt), item_id:str(opt), site_id:str(opt), limit:integer(opt)
GET    /api/masters/smart/suppliers-for-item/{item_id}                   item_id:string(REQ), site_id:str(opt)
GET    /api/masters/smart/units-for-item/{item_id}                       item_id:string(REQ)
GET    /api/masters/smart/vehicles                                       search:str(opt), vehicle_type:str(opt), limit:integer(opt)
GET    /api/masters/units                                                unit_type:str(opt), search:str(opt)
POST   /api/masters/units                                                 Body:UnitRequest
DELETE /api/masters/units/{unit_id}                                      unit_id:string(REQ)
PUT    /api/masters/units/{unit_id}                                      unit_id:string(REQ) Body:UnitRequest
GET    /api/masters/vehicles                                             vehicle_type:str(opt), owner_type:str(opt), search:str(opt)
POST   /api/masters/vehicles                                              Body:VehicleRequest
PUT    /api/masters/vehicles/{vehicle_id}                                vehicle_id:string(REQ) Body:VehicleRequest
```

### Other (21)
```
GET    /api/                                                             
GET    /api/bank-accounts                                                
POST   /api/bank-accounts                                                 Body:BankAccountRequest
PUT    /api/bank-accounts/{account_id}                                   account_id:string(REQ) Body:BankAccountRequest
POST   /api/cache/flush                                                  
GET    /api/cache/stats                                                  
GET    /api/health                                                       
GET    /api/items                                                        category:str(opt)
POST   /api/items                                                         Body:ItemRequest
PUT    /api/items/{item_id}                                              item_id:string(REQ) Body:ItemRequest
GET    /api/parties                                                      party_type:str(opt), status:str(opt)
POST   /api/parties                                                       Body:PartyRequest
GET    /api/parties/{party_id}                                           party_id:string(REQ)
PUT    /api/parties/{party_id}                                           party_id:string(REQ) Body:PartyRequest
GET    /api/projects                                                     
POST   /api/projects                                                      Body:ProjectRequest
PUT    /api/projects/{project_id}                                        project_id:string(REQ) Body:ProjectRequest
GET    /api/sites                                                        project_id:str(opt), status:str(opt)
POST   /api/sites                                                         Body:SiteRequest
PUT    /api/sites/{site_id}                                              site_id:string(REQ) Body:SiteRequest
GET    /api/staff/salary-site/{party_id}                                 party_id:string(REQ)
```

### Outstanding (5)
```
GET    /api/outstanding/payables                                         site_ids:str(opt), party_types:str(opt), party_ids:str(opt), date_from:str(opt), date_to:str(opt), checked:str(opt)
GET    /api/outstanding/receivable-entries                               site_id:str(opt)
POST   /api/outstanding/receivable-entries                                Body:ReceivableEntryRequest
PUT    /api/outstanding/receivable-entries/{entry_id}                    entry_id:string(REQ) Body:ReceivableEntryRequest
GET    /api/outstanding/receivables                                      site_ids:str(opt), receivable_types:str(opt), date_from:str(opt), date_to:str(opt)
```

### P2 (8)
```
GET    /api/p2/dashboard                                                 date_from:str(opt), date_to:str(opt), party_id:str(opt)
GET    /api/p2/deals                                                     status:str(opt), party_id:str(opt), date_from:str(opt), date_to:str(opt), checked_status:str(opt), page:integer(opt), limit:integer(opt)
POST   /api/p2/deals                                                      Body:P2DealCreate
GET    /api/p2/deals/{deal_id}                                           deal_id:string(REQ)
POST   /api/p2/deals/{deal_id}/cancel                                    deal_id:string(REQ)
GET    /api/p2/receipts                                                  deal_id:str(opt), date_from:str(opt), date_to:str(opt), page:integer(opt), limit:integer(opt)
POST   /api/p2/receipts                                                   Body:P2ReceiptCreate
GET    /api/p2/supplier-summary                                          date_from:str(opt), date_to:str(opt)
```

### P2 Reports (6)
```
GET    /api/p2-reports/catalog                                           
GET    /api/p2-reports/commission-cost                                   party_ids:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/p2-reports/deal-summary                                      party_ids:str(opt), status:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/p2-reports/party-statement                                   party_id:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/p2-reports/pending                                           party_ids:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/p2-reports/receipts                                          party_ids:str(opt), date_from:str(opt), date_to:str(opt)
```

### Payment Types (4)
```
GET    /api/payment-types                                                
POST   /api/payment-types                                                 Body:PaymentTypeRequest
POST   /api/payment-types/seed                                           
PUT    /api/payment-types/{type_id}                                      type_id:string(REQ) Body:PaymentTypeRequest
```

### Profit Settings (4)
```
GET    /api/profit-settings                                              
PUT    /api/profit-settings                                               Body:ProfitSettingsRequest
GET    /api/profit-settings/reconciliation                               site_ids:str(opt), date_from:str(opt), date_to:str(opt), checked:str(opt)
GET    /api/profit-settings/site-profit                                  date_from:str(opt), date_to:str(opt), checked:str(opt)
```

### Reports (62)
```
GET    /api/reports/catalog                                              
GET    /api/reports/export/{section}/{report_slug}                       section:string(REQ), report_slug:string(REQ), format:string(opt), period:string(opt), from_date:string(opt), to_date:string(opt), site_id:string(opt)
GET    /api/reports/financial/bank-reconciliation                        period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/financial/bills-analysis                             period:string(opt), from_date:string(opt), to_date:string(opt), site_id:string(opt)
GET    /api/reports/financial/budget-variance                            period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/financial/cash-flow                                  period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/financial/expenses-analysis                          period:string(opt), from_date:string(opt), to_date:string(opt), site_id:string(opt)
GET    /api/reports/financial/outstanding-payables                       
GET    /api/reports/financial/outstanding-receivables                    
GET    /api/reports/financial/payments-analysis                          period:string(opt), from_date:string(opt), to_date:string(opt), site_id:string(opt)
GET    /api/reports/financial/profitability                              period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/financial/receipts-analysis                          period:string(opt), from_date:string(opt), to_date:string(opt), site_id:string(opt)
GET    /api/reports/financial/summary                                    period:string(opt), from_date:string(opt), to_date:string(opt), site_id:string(opt)
GET    /api/reports/financial/tax-summary                                period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/inventory/abc-analysis                               
GET    /api/reports/inventory/consumption-analysis                       period:string(opt), from_date:string(opt), to_date:string(opt), site_id:string(opt)
GET    /api/reports/inventory/dead-stock                                 
GET    /api/reports/inventory/expiry-tracking                            
GET    /api/reports/inventory/grn-register                               period:string(opt), from_date:string(opt), to_date:string(opt), site_id:string(opt)
GET    /api/reports/inventory/movement-summary                           period:string(opt), from_date:string(opt), to_date:string(opt), site_id:string(opt)
GET    /api/reports/inventory/rate-variance                              period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/inventory/reorder-analysis                           
GET    /api/reports/inventory/site-wise-stock                            
GET    /api/reports/inventory/stock-summary                              site_id:string(opt)
GET    /api/reports/inventory/supplier-wise-purchase                     period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/inventory/transfer-register                          period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/operations/approval-workflow                         
GET    /api/reports/operations/audit-trail                               period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/operations/challan-register                          period:string(opt), from_date:string(opt), to_date:string(opt), site_id:string(opt)
GET    /api/reports/operations/checking-status                           
GET    /api/reports/operations/compliance-checklist                      
GET    /api/reports/operations/data-quality                              
GET    /api/reports/operations/document-aging                            
GET    /api/reports/operations/exception-report                          period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/operations/kpi-dashboard                             period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/operations/mismatch-report                           
GET    /api/reports/operations/summary-dashboard                         period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/operations/user-activity                             period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/parties/compliance-status                            
GET    /api/reports/parties/credit-analysis                              
GET    /api/reports/parties/inactive-parties                             
GET    /api/reports/parties/labour-contractor-analysis                   period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/parties/ledger/{party_id}                            party_id:string(REQ), period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/parties/new-parties                                  period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/parties/outstanding-summary                          
GET    /api/reports/parties/payment-history                              party_id:string(opt), period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/parties/rate-comparison                              item_name:string(opt)
GET    /api/reports/parties/subcontractor-analysis                       period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/parties/supplier-analysis                            period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/parties/transaction-summary                          party_id:string(REQ), period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/projects/cost-analysis                               project_id:string(opt), period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/projects/daily-progress                              site_id:string(opt), date:string(opt)
GET    /api/reports/projects/equipment-utilization                       period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/projects/labour-analysis                             period:string(opt), from_date:string(opt), to_date:string(opt), site_id:string(opt)
GET    /api/reports/projects/material-consumption-vs-budget              project_id:string(opt)
GET    /api/reports/projects/monthly-review                              site_id:string(opt), month:string(opt)
GET    /api/reports/projects/overview                                    
GET    /api/reports/projects/progress-tracking                           
GET    /api/reports/projects/resource-utilization                        period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/projects/site-performance                            period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/projects/subcontractor-performance                   period:string(opt), from_date:string(opt), to_date:string(opt)
GET    /api/reports/projects/weekly-summary                              site_id:string(opt)
```

### Reports Legacy (11)
```
GET    /api/reports/bank-book                                            bank_account_id:str(opt), from_date:str(opt), to_date:str(opt)
GET    /api/reports/bill-register                                        site_id:str(opt), party_type:str(opt), from_date:str(opt), to_date:str(opt)
GET    /api/reports/challan-register                                     site_id:str(opt), from_date:str(opt), to_date:str(opt)
GET    /api/reports/checking-summary                                     
GET    /api/reports/dues-summary                                         site_id:str(opt), party_type:str(opt)
GET    /api/reports/expense-register                                     site_id:str(opt), category:str(opt), from_date:str(opt), to_date:str(opt)
GET    /api/reports/export/excel                                         report_type:string(REQ), site_id:str(opt), party_type:str(opt), from_date:str(opt), to_date:str(opt)
GET    /api/reports/export/pdf                                           report_type:string(REQ), site_id:str(opt), party_type:str(opt), from_date:str(opt), to_date:str(opt)
GET    /api/reports/party-outstanding                                    party_type:str(opt)
GET    /api/reports/payment-register                                     site_id:str(opt), party_type:str(opt), from_date:str(opt), to_date:str(opt)
GET    /api/reports/site-profit                                          from_date:str(opt), to_date:str(opt)
```

### Roznamcha (12)
```
POST   /api/roznamcha/adjustment                                          Body:routers__roznamcha__AdjustmentRequest
POST   /api/roznamcha/expense                                             Body:ExpenseDebitRequest
GET    /api/roznamcha/expense-categories                                 
GET    /api/roznamcha/expenses                                           site_id:str(opt), wallet_id:str(opt), category:str(opt), checked_status:str(opt), date_from:str(opt), date_to:str(opt), page:integer(opt), limit:integer(opt)
POST   /api/roznamcha/expenses/{expense_id}/check                        expense_id:string(REQ), status:string(opt)
GET    /api/roznamcha/ledger/{wallet_id}                                 wallet_id:string(REQ), date_from:str(opt), date_to:str(opt), page:integer(opt), limit:integer(opt)
POST   /api/roznamcha/transfer                                            Body:routers__roznamcha__TransferRequest
GET    /api/roznamcha/wallets                                            wallet_type:str(opt), active:str(opt)
POST   /api/roznamcha/wallets                                             Body:WalletCreate
GET    /api/roznamcha/wallets/{wallet_id}                                wallet_id:string(REQ)
PUT    /api/roznamcha/wallets/{wallet_id}                                wallet_id:string(REQ) Body:WalletCreate
PUT    /api/roznamcha/wallets/{wallet_id}/toggle                         wallet_id:string(REQ)
```

### Roznamcha Reports (6)
```
GET    /api/roznamcha-reports/catalog                                    
GET    /api/roznamcha-reports/pending-expenses                           site_ids:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/roznamcha-reports/site-expenses                              date_from:str(opt), date_to:str(opt), site_ids:str(opt), categories:str(opt)
GET    /api/roznamcha-reports/staff-expenses                             date_from:str(opt), date_to:str(opt), staff_ids:str(opt), categories:str(opt)
GET    /api/roznamcha-reports/transfers-summary                          date_from:str(opt), date_to:str(opt), staff_ids:str(opt), site_ids:str(opt)
GET    /api/roznamcha-reports/wallet-balances                            wallet_type:str(opt)
```

### Salary (3)
```
GET    /api/salary/entries                                               salary_month:str(opt), staff_party_id:str(opt), site_id:str(opt), date_from:str(opt), date_to:str(opt), page:integer(opt), limit:integer(opt)
POST   /api/salary/entries                                                Body:SalaryEntry
GET    /api/salary/site-resolution/{staff_party_id}                      staff_party_id:string(REQ)
```

### Simple Reports (27)
```
GET    /api/simple-reports/catalog                                       
GET    /api/simple-reports/company/cashflow                              date_from:str(opt), date_to:str(opt), site_ids:str(opt)
GET    /api/simple-reports/company/detailed-analysis                     date_from:str(opt), date_to:str(opt), site_ids:str(opt), include_office:string(opt)
GET    /api/simple-reports/company/gross-profit                          date_from:str(opt), date_to:str(opt), site_ids:str(opt), checked:str(opt)
GET    /api/simple-reports/company/money-summary                         date_from:str(opt), date_to:str(opt), site_ids:str(opt), checked:str(opt)
GET    /api/simple-reports/company/net-profit                            date_from:str(opt), date_to:str(opt), checked:str(opt)
GET    /api/simple-reports/company/where-money-went                      date_from:str(opt), date_to:str(opt), site_ids:str(opt)
GET    /api/simple-reports/payments/by-bank                              date_from:str(opt), date_to:str(opt), bank_ids:str(opt), checked:str(opt)
GET    /api/simple-reports/payments/by-party-type                        date_from:str(opt), date_to:str(opt), site_ids:str(opt), checked:str(opt)
GET    /api/simple-reports/payments/due-vs-paid                          date_from:str(opt), date_to:str(opt), site_ids:str(opt), party_ids:str(opt)
GET    /api/simple-reports/payments/recent                               party_types:str(opt), site_ids:str(opt), limit:integer(opt)
GET    /api/simple-reports/payments/summary                              date_from:str(opt), date_to:str(opt), site_ids:str(opt), payment_types:str(opt), party_types:str(opt), party_ids:str(opt), bank_ids:str(opt), checked:str(opt)
GET    /api/simple-reports/people/labour-subcontract                     date_from:str(opt), date_to:str(opt), party_ids:str(opt), site_ids:str(opt)
GET    /api/simple-reports/people/lender-interest                        
GET    /api/simple-reports/people/party-summary                          date_from:str(opt), date_to:str(opt), party_type:str(opt), party_ids:str(opt), site_ids:str(opt), checked:str(opt)
GET    /api/simple-reports/people/staff-advance                          site_ids:str(opt), party_ids:str(opt)
GET    /api/simple-reports/people/transactions                           date_from:str(opt), date_to:str(opt), party_ids:str(opt), site_ids:str(opt), checked:str(opt)
GET    /api/simple-reports/sites/cost-split                              date_from:str(opt), date_to:str(opt), site_ids:str(opt)
GET    /api/simple-reports/sites/due-snapshot                            site_ids:str(opt)
GET    /api/simple-reports/sites/material-summary                        site_ids:str(opt), item_ids:str(opt)
GET    /api/simple-reports/sites/money-snapshot                          date_from:str(opt), date_to:str(opt), site_ids:str(opt), checked:str(opt)
GET    /api/simple-reports/sites/unchecked-control                       site_ids:str(opt)
GET    /api/simple-reports/suppliers/due-summary                         date_from:str(opt), date_to:str(opt), site_ids:str(opt), supplier_ids:str(opt), item_ids:str(opt), checked:str(opt)
GET    /api/simple-reports/suppliers/item-spend                          date_from:str(opt), date_to:str(opt), site_ids:str(opt), supplier_ids:str(opt), item_ids:str(opt)
GET    /api/simple-reports/suppliers/rate-compare                        item_ids:str(opt), supplier_ids:str(opt), site_ids:str(opt)
GET    /api/simple-reports/suppliers/transactions                        date_from:str(opt), date_to:str(opt), site_ids:str(opt), supplier_ids:str(opt), checked:str(opt)
GET    /api/simple-reports/suppliers/unchecked                           date_from:str(opt), date_to:str(opt), site_ids:str(opt), supplier_ids:str(opt)
```

### Site Transfer Reports (11)
```
GET    /api/site-transfer-reports/by-destination                         date_from:str(opt), date_to:str(opt)
GET    /api/site-transfer-reports/by-item                                date_from:str(opt), date_to:str(opt)
GET    /api/site-transfer-reports/by-source                              date_from:str(opt), date_to:str(opt)
GET    /api/site-transfer-reports/catalog                                
GET    /api/site-transfer-reports/delayed-receipts                       days_threshold:integer(opt)
GET    /api/site-transfer-reports/exceptions                             date_from:str(opt), date_to:str(opt)
GET    /api/site-transfer-reports/in-transit                             date_from:str(opt), date_to:str(opt)
GET    /api/site-transfer-reports/register                               source_sites:str(opt), dest_sites:str(opt), statuses:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/site-transfer-reports/summary                                source_sites:str(opt), dest_sites:str(opt), date_from:str(opt), date_to:str(opt)
GET    /api/site-transfer-reports/value-impact                           date_from:str(opt), date_to:str(opt)
GET    /api/site-transfer-reports/warehouse-movement                     date_from:str(opt), date_to:str(opt)
```

### Site Transfers (8)
```
GET    /api/site-transfers                                               status:str(opt), source_site_id:str(opt), destination_site_id:str(opt), date_from:str(opt), date_to:str(opt), page:integer(opt), limit:integer(opt)
POST   /api/site-transfers                                                Body:SiteTransferRequest
GET    /api/site-transfers/{transfer_id}                                 transfer_id:string(REQ)
POST   /api/site-transfers/{transfer_id}/approve                         transfer_id:string(REQ)
POST   /api/site-transfers/{transfer_id}/close                           transfer_id:string(REQ)
POST   /api/site-transfers/{transfer_id}/dispatch                        transfer_id:string(REQ)
POST   /api/site-transfers/{transfer_id}/quick-complete                  transfer_id:string(REQ)
POST   /api/site-transfers/{transfer_id}/receive                         transfer_id:string(REQ)
```

### Stock Count (5)
```
GET    /api/stock-count/sessions                                         site_id:str(opt), status:str(opt)
POST   /api/stock-count/sessions                                          Body:CreateStockCountRequest
GET    /api/stock-count/sessions/{session_id}                            session_id:string(REQ)
POST   /api/stock-count/sessions/{session_id}/approve                    session_id:string(REQ) Body:ApproveStockCountRequest
GET    /api/stock-count/site-stock/{site_id}                             site_id:string(REQ)
```

### Transactions (24)
```
GET    /api/bills                                                        site_id:str(opt), party_id:str(opt), bill_type:str(opt), checked_status:str(opt), from_date:str(opt), to_date:str(opt), page:integer(opt), limit:integer(opt)
POST   /api/bills                                                         Body:BillRequest
GET    /api/bills/{bill_id}                                              bill_id:string(REQ)
PUT    /api/bills/{bill_id}                                              bill_id:string(REQ) Body:BillRequest
GET    /api/challans                                                     site_id:str(opt), party_id:str(opt), status:str(opt), checked_status:str(opt), from_date:str(opt), to_date:str(opt), page:integer(opt), limit:integer(opt)
POST   /api/challans                                                      Body:ChallanRequest
GET    /api/challans/{challan_id}                                        challan_id:string(REQ)
PUT    /api/challans/{challan_id}                                        challan_id:string(REQ) Body:ChallanRequest
POST   /api/challans/{challan_id}/approve                                challan_id:string(REQ)
POST   /api/challans/{challan_id}/convert-to-bill                        challan_id:string(REQ)
GET    /api/checking/pending                                             module:str(opt)
POST   /api/checking/{module}/{entry_id}/verify                          module:string(REQ), entry_id:string(REQ) Body:CheckRequest
GET    /api/expenses                                                     site_id:str(opt), category:str(opt), checked_status:str(opt), from_date:str(opt), to_date:str(opt), page:integer(opt), limit:integer(opt)
POST   /api/expenses                                                      Body:ExpenseRequest
GET    /api/expenses/{expense_id}                                        expense_id:string(REQ)
PUT    /api/expenses/{expense_id}                                        expense_id:string(REQ) Body:ExpenseRequest
GET    /api/govt-receipts                                                site_id:str(opt), checked_status:str(opt), from_date:str(opt), to_date:str(opt), page:integer(opt), limit:integer(opt)
POST   /api/govt-receipts                                                 Body:GovtReceiptRequest
GET    /api/ledgers/{party_id}                                           party_id:string(REQ), from_date:str(opt), to_date:str(opt), site_ids:str(opt)
GET    /api/ledgers/{party_id}/export/{fmt}                              party_id:string(REQ), fmt:string(REQ), from_date:str(opt), to_date:str(opt), site_ids:str(opt)
GET    /api/payments                                                     site_id:str(opt), party_id:str(opt), payment_type:str(opt), bank_account_id:str(opt), checked_status:str(opt), from_date:str(opt), to_date:str(opt), page:integer(opt), limit:integer(opt)
POST   /api/payments                                                      Body:PaymentRequest
GET    /api/payments/{payment_id}                                        payment_id:string(REQ)
PUT    /api/payments/{payment_id}                                        payment_id:string(REQ) Body:PaymentRequest
```

### Uploads (4)
```
GET    /api/files/{company_id}/{filename}                                company_id:string(REQ), filename:string(REQ)
POST   /api/upload                                                        Body:Body_upload_file_api_upload_post
POST   /api/{module}/{entity_id}/attachments                             module:string(REQ), entity_id:string(REQ) Body:Body_add_attachment_api__module___entity_id__attachments_post
DELETE /api/{module}/{entity_id}/attachments/{filename}                  module:string(REQ), entity_id:string(REQ), filename:string(REQ)
```

## ALL REQUEST BODY SCHEMAS

### ApproveStockCountRequest
```
  approve: boolean default=True
  remarks: string
```

### ApproveUserRequest
```
  user_id: string [REQUIRED]
  designation_id: string [REQUIRED]
  assigned_site_ids: array of string default=[]
```

### BGChargeCreate
```
  charge_date: string [REQUIRED]
  charge_type: string [REQUIRED]
  amount: number [REQUIRED]
  gst_amount: number default=0
  payment_reference: string
  remarks: string
```

### BGCreate
```
  site_id: string [REQUIRED]
  bg_number: string [REQUIRED]
  bank_account_id: string [REQUIRED]
  beneficiary_name: string
  bg_amount: number [REQUIRED]
  issue_date: string [REQUIRED]
  expiry_date: string [REQUIRED]
  linked_fd_id: string
  notes: string
```

### BankAccountRequest
```
  bank_name: string [REQUIRED]
  account_name: string [REQUIRED]
  account_no: string [REQUIRED]
  ifsc_code: string [REQUIRED]
  branch: string
  opening_balance: number default=0.0
```

### BillLineRequest
```
  item_id: string
  item_name: string [REQUIRED]
  description: string
  unit: string default=nos
  quantity: number default=0.0
  rate: number default=0.0
  amount: number default=0.0
  tax_percent: number default=0.0
  tax_amount: number default=0.0
  total_amount: number default=0.0
```

### BillRequest
```
  bill_date: string [REQUIRED]
  bill_type: string [REQUIRED]
  site_id: string [REQUIRED]
  party_id: string [REQUIRED]
  party_type: string [REQUIRED]
  source_challan_id: string
  line_items: array of obj default=[]
  subtotal: number default=0.0
  discount_type: string default=flat
  discount_value: number default=0.0
  discount_amount: number default=0.0
  transport_charge: number default=0.0
  labour_charge: number default=0.0
  other_charge: number default=0.0
  gst_percent: number default=0.0
  gst_amount: number default=0.0
  tax_amount: number default=0.0
  total_amount: number default=0.0
  grand_total: number default=0.0
  due_date: string
  remarks: string
```

### Body_add_attachment_api__module___entity_id__attachments_post
```
  file: string [REQUIRED]
```

### Body_upload_file_api_upload_post
```
  file: string [REQUIRED]
```

### ChallanLineRequest
```
  item_id: string
  item_name: string [REQUIRED]
  unit: string default=nos
  quantity: number default=0.0
  rate: number default=0.0
  amount: number default=0.0
  remarks: string
```

### ChallanRequest
```
  challan_date: string [REQUIRED]
  site_id: string [REQUIRED]
  party_id: string
  party_type: string default=supplier
  vehicle_no: string
  line_items: array of obj default=[]
  discount_type: string default=flat
  discount_value: number default=0.0
  discount_amount: number default=0.0
  transport_charge: number default=0.0
  labour_charge: number default=0.0
  other_charge: number default=0.0
  gst_percent: number default=0.0
  gst_amount: number default=0.0
  grand_total: number default=0.0
  remarks: string
```

### CheckRequest
```
  checked_status: string [REQUIRED]
  comment: string
```

### CompanySignupRequest
```
  company_name: string [REQUIRED]
  phone: string [REQUIRED]
  owner_name: string [REQUIRED]
  company_code: string [REQUIRED]
```

### ConsumptionRequest
```
  consumption_date: string [REQUIRED]
  site_id: string [REQUIRED]
  items: array of object [REQUIRED]
  issued_to: string
  work_description: string
  remarks: string
```

### CostCenterRequest
```
  name: string [REQUIRED]
  code: string [REQUIRED]
  site_id: string
  parent_id: string
  budget: number default=0.0
```

### CreateStockCountRequest
```
  site_id: string [REQUIRED]
  count_date: string [REQUIRED]
  items: array of obj [REQUIRED]
  remarks: string
```

### DepartmentRequest
```
  name: string [REQUIRED]
  code: string
  head_user_id: string
```

### DesignationRequest
```
  name: string [REQUIRED]
  description: string
  is_admin: boolean default=False
  permissions: array of string default=[]
```

### EmployeeSignupRequest
```
  company_code: string [REQUIRED]
  phone: string [REQUIRED]
  name: string [REQUIRED]
```

### EquipmentRequest
```
  name: string [REQUIRED]
  code: string
  equipment_type: string [REQUIRED]
  owner_type: string [REQUIRED]
  owner_party_id: string
  hourly_rate: number default=0.0
  daily_rate: number default=0.0
  current_site_id: string
```

### ExpenseCategoryRequest
```
  name: string [REQUIRED]
  code: string
  parent_id: string
  is_reimbursable: boolean default=False
  requires_approval: boolean default=False
  gl_code: string
```

### ExpenseDebitRequest
```
  wallet_id: string [REQUIRED]
  amount: number [REQUIRED]
  entry_date: string [REQUIRED]
  site_id: string [REQUIRED]
  paid_to_name: string [REQUIRED]
  linked_party_id: string
  linked_party_type: string
  category: string [REQUIRED]
  purpose: string
  bill_ref: string
  challan_ref: string
  payment_mode: string default=cash
  remarks: string
  attachment: string
```

### ExpenseRequest
```
  expense_date: string [REQUIRED]
  site_id: string [REQUIRED]
  category: string [REQUIRED]
  description: string [REQUIRED]
  party_id: string
  bank_account_id: string
  is_cash: boolean default=True
  amount: number [REQUIRED]
  remarks: string
```

### ExportRequest
```
  report_name: string [REQUIRED]
  data: ? [REQUIRED]
  format: string default=excel
```

### FDClose
```
  amount_received: number [REQUIRED]
  interest_earned: number default=0
  close_date: string [REQUIRED]
  interest_to_site: boolean default=True
```

### FDCreate
```
  site_id: string [REQUIRED]
  bank_account_id: string [REQUIRED]
  fd_number: string [REQUIRED]
  principal_amount: number [REQUIRED]
  start_date: string [REQUIRED]
  maturity_date: string [REQUIRED]
  interest_rate: number
  maturity_amount: number
  notes: string
```

### GRNRequest
```
  grn_date: string [REQUIRED]
  site_id: string [REQUIRED]
  party_id: string
  source_challan_id: string
  items: array of object [REQUIRED]
  vehicle_no: string
  remarks: string
```

### GovtReceiptRequest
```
  receipt_date: string [REQUIRED]
  site_id: string [REQUIRED]
  ra_bill_no: string
  expected_amount: number
  gross_amount: number [REQUIRED]
  tds_deduction: number default=0.0
  gst_deduction: number default=0.0
  retention_deduction: number default=0.0
  other_deduction: number default=0.0
  net_amount: number [REQUIRED]
  payment_mode: string default=cheque
  cheque_no: string
  bank_account_id: string
  remarks: string
```

### HSNCodeRequest
```
  code: string [REQUIRED]
  description: string [REQUIRED]
  gst_rate: number default=18.0
```

### HTTPValidationError
```
  detail: array of obj
```

### InterestEntryRequest
```
  period_label: string [REQUIRED]
  interest_due: number [REQUIRED]
  interest_paid: number [REQUIRED]
  remarks: string
```

### ItemCategoryRequest
```
  name: string [REQUIRED]
  code: string
  parent_id: string
  description: string
```

### ItemRequest
```
  name: string [REQUIRED]
  code: string
  unit: string [REQUIRED]
  hsn_code: string
  category: string
  description: string
```

### ItemSupplierMappingRequest
```
  item_id: string [REQUIRED]
  supplier_party_id: string [REQUIRED]
  unit_id: string
  last_rate: number default=0.0
  min_order_qty: number default=0.0
  lead_time_days: integer default=0
  is_preferred: boolean default=False
```

### ItemUnitMappingRequest
```
  item_id: string [REQUIRED]
  unit_id: string [REQUIRED]
  is_primary: boolean default=False
  conversion_factor: number default=1.0
```

### LabourCategoryRequest
```
  name: string [REQUIRED]
  code: string
  daily_rate: number default=0.0
  overtime_rate: number default=0.0
```

### LoanRequest
```
  lender_party_id: string [REQUIRED]
  principal_amount: number [REQUIRED]
  interest_rate: number [REQUIRED]
  start_date: string [REQUIRED]
  end_date: string
  repayment_terms: string
  bank_account_id: string
  remarks: string
```

### LoginRequest
```
  company_code: string [REQUIRED]
  phone: string [REQUIRED]
```

### P2DealCreate
```
  deal_date: string [REQUIRED]
  counterparty_party_id: string [REQUIRED]
  bill_amount: number [REQUIRED]
  commission_type: string default=PERCENT
  commission_rate_or_amount: number default=3.0
  notes: string
  attachment: string
```

### P2ReceiptCreate
```
  p2_deal_id: string [REQUIRED]
  receipt_date: string [REQUIRED]
  amount_received: number [REQUIRED]
  mode: string default=bank
  bank_account_id: string
  reference_no: string
  remarks: string
```

### PartyRequest
```
  party_type: string [REQUIRED]
  name: string [REQUIRED]
  code: string
  phone: string
  email: string
  address: string
  gstin: string
  pan: string
  bank_name: string
  bank_account_no: string
  bank_ifsc: string
  opening_balance: number default=0.0
  opening_balance_type: string default=cr
  assigned_site_id: string
```

### PaymentRequest
```
  payment_date: string [REQUIRED]
  payment_type: string [REQUIRED]
  site_id: string [REQUIRED]
  party_id: string [REQUIRED]
  party_type: string [REQUIRED]
  bank_account_id: string
  is_cash: boolean default=False
  amount: number [REQUIRED]
  reference_no: string
  bill_references: array of string default=[]
  remarks: string
```

### PaymentTypeRequest
```
  name: string [REQUIRED]
  code: string [REQUIRED]
  description: string
  applicable_party_types: array of string default=[]
  is_active: boolean default=True
```

### ProfitSettingsRequest
```
  revenue_basis: string default=gross
  party_type_rules: object default={}
  cost_categories: object default={}
  daily_kharch_category: string default=overhead
```

### ProjectRequest
```
  name: string [REQUIRED]
  code: string [REQUIRED]
  description: string
  client_name: string
  work_order_no: string
  work_order_value: number
  start_date: string
  expected_end_date: string
```

### RateContractRequest
```
  supplier_party_id: string [REQUIRED]
  item_id: string [REQUIRED]
  unit_id: string [REQUIRED]
  rate: number [REQUIRED]
  valid_from: string [REQUIRED]
  valid_to: string [REQUIRED]
  min_qty: number default=0.0
  max_qty: number
  terms: string
```

### ReceivableEntryRequest
```
  party_id: string
  party_type: string default=other
  site_id: string
  expected_amount: number [REQUIRED]
  received_amount: number default=0
  due_date: string
  category: string default=
  description: string default=
  remarks: string
```

### RestoreRequest
```
  backup_name: string [REQUIRED]
  confirmation_text: string [REQUIRED]
```

### RunBackupRequest
```
  confirm: boolean default=False
```

### SalaryEntry
```
  staff_party_id: string [REQUIRED]
  amount: number [REQUIRED]
  salary_month: string [REQUIRED]
  payment_date: string [REQUIRED]
  payment_mode: string default=bank
  bank_account_id: string
  is_cash: boolean default=False
  remarks: string
  override_site_id: string
```

### SavedFilterRequest
```
  name: string [REQUIRED]
  page: string [REQUIRED]
  filters: object [REQUIRED]
```

### SettlementRequest
```
  settlement_date: string [REQUIRED]
  amount: number [REQUIRED]
  remarks: string
```

### SitePartyMappingRequest
```
  site_id: string [REQUIRED]
  party_id: string [REQUIRED]
  relationship: string [REQUIRED]
```

### SiteRequest
```
  project_id: string [REQUIRED]
  name: string [REQUIRED]
  code: string [REQUIRED]
  address: string
  is_office: boolean default=False
```

### SiteTransferRequest
```
  transfer_date: string [REQUIRED]
  source_site_id: string [REQUIRED]
  destination_site_id: string [REQUIRED]
  line_items: array of obj default=[]
  remarks: string
  vehicle_no: string
```

### StaffAdvanceRequest
```
  advance_date: string [REQUIRED]
  staff_party_id: string [REQUIRED]
  amount: number [REQUIRED]
  bank_account_id: string
  is_cash: boolean default=True
  purpose: string
  remarks: string
```

### StockCountItemRequest
```
  item_id: string [REQUIRED]
  item_name: string [REQUIRED]
  unit: string [REQUIRED]
  physical_qty: number [REQUIRED]
  remarks: string
```

### TransferLineItem
```
  item_id: string
  item_name: string [REQUIRED]
  unit: string default=nos
  quantity: number default=0
  rate: number default=0
  amount: number default=0
```

### UnitRequest
```
  name: string [REQUIRED]
  symbol: string [REQUIRED]
  unit_type: string [REQUIRED]
  conversion_factor: number default=1.0
  base_unit_id: string
```

### ValidationError
```
  loc: array of obj [REQUIRED]
  msg: string [REQUIRED]
  type: string [REQUIRED]
```

### VehicleRequest
```
  vehicle_no: string [REQUIRED]
  vehicle_type: string [REQUIRED]
  owner_type: string [REQUIRED]
  owner_party_id: string
  capacity: string
```

### WalletCreate
```
  wallet_type: string [REQUIRED]
  owner_id: string [REQUIRED]
  name: string [REQUIRED]
  opening_balance: number default=0
```

### WidgetSettingsRequest
```
  visible_widgets: array of string default=[]
```

### WipeRequest
```
  confirmation_text: string [REQUIRED]
  dry_run: boolean default=True
```

### routers__inventory__AdjustmentRequest
```
  adjustment_date: string [REQUIRED]
  site_id: string [REQUIRED]
  adjustment_type: string [REQUIRED]
  items: array of object [REQUIRED]
  remarks: string
```

### routers__inventory__TransferRequest
```
  transfer_date: string [REQUIRED]
  from_site_id: string [REQUIRED]
  to_site_id: string [REQUIRED]
  items: array of object [REQUIRED]
  remarks: string
```

### routers__roznamcha__AdjustmentRequest
```
  wallet_id: string [REQUIRED]
  entry_type: string [REQUIRED]
  amount: number [REQUIRED]
  entry_date: string [REQUIRED]
  reason: string [REQUIRED]
```

### routers__roznamcha__TransferRequest
```
  from_wallet_id: string [REQUIRED]
  to_wallet_id: string [REQUIRED]
  amount: number [REQUIRED]
  entry_date: string [REQUIRED]
  narration: string
  attachment: string
```

## ENUM VALUES
```
party_type: supplier | subcontractor | labour_contractor | staff | lender
bill_type: supplier_bill | subcontractor_bill | labour_bill | staff_claim | office_expense | site_transfer_bill
payment_type: supplier_payment | subcontractor_payment | labour_payment | staff_salary | staff_advance | staff_reimbursement
checked_status: unchecked | checked | rejected
fd_status: ACTIVE | MATURED | BROKEN | CLOSED
bg_status: ACTIVE | CLOSED | EXPIRED | CLAIMED
wallet_type: STAFF | SITE | HQ
period: fy | q1 | q2 | q3 | q4 | ytd | last30 | last90 | custom
unit_type: weight | volume | count | length | area
commission_type: PERCENT | FLAT
```

## RESPONSE KEYS (what each list endpoint returns)
```
  /api/bills                                    -> bills
  /api/challans                                 -> challans
  /api/payments                                 -> payments
  /api/expenses                                 -> expenses
  /api/govt-receipts                            -> receipts
  /api/parties                                  -> parties
  /api/items                                    -> items
  /api/sites                                    -> sites
  /api/bank-accounts                            -> accounts
  /api/loans                                    -> loans
  /api/staff-advances                           -> advances
  /api/users                                    -> users
  /api/salary/entries                           -> entries
  /api/checking/pending                         -> entries
  /api/roznamcha/wallets                        -> wallets
  /api/p2/deals                                 -> deals
  /api/fd-bg/fd                                 -> fds
  /api/fd-bg/bg                                 -> bgs
  /api/site-transfers                           -> transfers
  /api/inventory/stock                          -> stocks
  /api/masters/smart/parties                    -> parties
  /api/masters/smart/items                      -> items
  /api/designations                             -> designations
  /api/permissions                              -> permissions
  /api/dashboard/stats                          -> {challans:{},bills:{},payments:{},expenses:{},receipts:{},total_unchecked,pending_users}
  Paginated: {<key>:[...], total:N, page:N, limit:N, pages:N}
  Detail: {bill:{...}} or {payment:{...}} etc
  Create: {message:'...', <entity>:{...}}
```

## FILTER PATTERNS
```
Date: from_date=YYYY-MM-DD&to_date=YYYY-MM-DD (or date_from/date_to)
Site: site_id=<uuid> or site_ids=<uuid1>,<uuid2> (comma-separated)
Party: party_id=<uuid> or party_ids=<uuid1>,<uuid2>
Pagination: page=1&limit=50
Status: checked_status=unchecked|checked|rejected
Search: search=<text> (smart dropdowns)
All filters optional. Omit = return all.
```
### Work Programme (35)
```
GET    /api/work-programme/sites/{site_id}/stages               site_id:str(REQ)
POST   /api/work-programme/sites/{site_id}/stages               site_id:str(REQ) Body:StageCreate
GET    /api/work-programme/stages/{stage_id}                    stage_id:str(REQ)
PUT    /api/work-programme/stages/{stage_id}                    stage_id:str(REQ) Body:StageUpdate
DELETE /api/work-programme/stages/{stage_id}                    stage_id:str(REQ)
POST   /api/work-programme/stages/{stage_id}/reorder            stage_id:str(REQ) Body:ReorderRequest
GET    /api/work-programme/stages/{stage_id}/prerequisites      stage_id:str(REQ)
POST   /api/work-programme/stages/{stage_id}/prerequisites      stage_id:str(REQ) Body:PrereqCreate
PUT    /api/work-programme/prerequisites/{prereq_id}            prereq_id:str(REQ) Body:PrereqUpdate
DELETE /api/work-programme/prerequisites/{prereq_id}            prereq_id:str(REQ)
GET    /api/work-programme/sites/{site_id}/monthly-grid         site_id:str(REQ)
POST   /api/work-programme/sites/{site_id}/monthly-grid         site_id:str(REQ) Body:MonthGridSave
PUT    /api/work-programme/month-plans/{plan_id}                plan_id:str(REQ) Body:MonthPlanUpdate
GET    /api/work-programme/sites/{site_id}/schedule-summary     site_id:str(REQ)
GET    /api/work-programme/stages/{stage_id}/boq                stage_id:str(REQ)
POST   /api/work-programme/stages/{stage_id}/boq                stage_id:str(REQ) Body:BOQItemCreate
PUT    /api/work-programme/boq/{boq_id}                         boq_id:str(REQ) Body:BOQItemUpdate
DELETE /api/work-programme/boq/{boq_id}                         boq_id:str(REQ)
POST   /api/work-programme/stages/{stage_id}/boq/import         stage_id:str(REQ) Body:BOQImport
POST   /api/work-programme/stages/{stage_id}/boq/copy-from      stage_id:str(REQ) Body:BOQCopyRequest
GET    /api/work-programme/stages/{stage_id}/materials/{mi}     stage_id:str(REQ) mi:int(REQ)
POST   /api/work-programme/stages/{stage_id}/materials/{mi}/expected    Body:MaterialBulk
POST   /api/work-programme/stages/{stage_id}/materials/{mi}/target      Body:MaterialBulk
POST   /api/work-programme/stages/{stage_id}/materials/{mi}/auto-calculate
GET    /api/work-programme/stages/{stage_id}/achieved/{mi}      stage_id:str(REQ) mi:int(REQ)
POST   /api/work-programme/stages/{stage_id}/achieved/{mi}      Body:AchievedBulk
POST   /api/work-programme/sites/{site_id}/sync-achieved        month_label:str(REQ)
GET    /api/work-programme/sites/{site_id}/reconciliation       month_label:str(opt)
POST   /api/work-programme/achieved/{achieved_id}/reconcile     Body:ReconcileRequest
GET    /api/work-programme/approvals                            site_id:str(opt) status:str(opt)
POST   /api/work-programme/approvals/{approval_id}/decide       Body:ApprovalDecision
GET    /api/work-programme/templates
POST   /api/work-programme/templates                            site_id:str(REQ) Body:TemplateCreate
POST   /api/work-programme/sites/{site_id}/apply-template/{tpl_id}
```

### WP Reports (15)
```
GET    /api/wp-reports/catalog
GET    /api/wp-reports/site-progress            site_id:str(REQ)
GET    /api/wp-reports/stage-progress           site_id:str(REQ) stage_id:str(opt)
GET    /api/wp-reports/delay-analysis           site_id:str(REQ)
GET    /api/wp-reports/boq-vs-actual            site_id:str(REQ) stage_id:str(opt)
GET    /api/wp-reports/monthly-material-usage   site_id:str(REQ) item_id:str(opt)
GET    /api/wp-reports/material-efficiency      site_id:str(REQ)
GET    /api/wp-reports/earned-value             site_id:str(REQ)
GET    /api/wp-reports/site-margin-impact       site_id:str(REQ)
GET    /api/wp-reports/cashflow-forecast        site_id:str(REQ) months_ahead:int(opt)
GET    /api/wp-reports/inventory-reconciliation site_id:str(REQ) month_label:str(opt)
GET    /api/wp-reports/stock-vs-plan            site_id:str(REQ)
GET    /api/wp-reports/supplier-performance
GET    /api/wp-reports/kpi-dashboard            site_id:str(opt)
GET    /api/wp-reports/multi-site-portfolio
GET    /api/wp-reports/stage-burn-rate          site_id:str(REQ) stage_id:str(REQ)
```
