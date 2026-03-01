"""
Database Models for Construction ERP
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Any
from datetime import datetime, timezone
from enum import Enum
import uuid

def generate_id() -> str:
    return str(uuid.uuid4())

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

# Enums
class UserStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    SUSPENDED = "suspended"

# DEPRECATED: PartyType, VoucherType, PaymentType Enums below are DEAD CODE.
# Actual party/bill/payment types are stored in DB collections (party_types, payment_types).
# These enums are NOT enforced at the API level. Kept temporarily for reference only.
# FIX: A001, A002, A003 — To be removed after full migration to dynamic types.

class PartyType(str, Enum):
    """DEPRECATED — Use party_types collection instead."""
    STAFF = "staff"
    SUBCONTRACTOR = "subcontractor"
    LABOUR_CONTRACTOR = "labour_contractor"
    SUPPLIER = "supplier"
    LENDER = "lender"
    BANK = "bank"
    GOVERNMENT = "government"

class ChallanStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    OFFICE_EDITED = "office_edited"
    APPROVED = "approved"
    CONVERTED = "converted"
    REJECTED = "rejected"

class CheckedStatus(str, Enum):
    UNCHECKED = "unchecked"
    CHECKED = "checked"
    REJECTED = "rejected"

class VoucherType(str, Enum):
    """DEPRECATED — Use bill_types collection instead (to be created)."""
    SUPPLIER_BILL = "supplier_bill"
    SUBCONTRACTOR_BILL = "subcontractor_bill"
    LABOUR_BILL = "labour_bill"
    STAFF_CLAIM = "staff_claim"
    INTEREST_ACCRUAL = "interest_accrual"
    OFFICE_EXPENSE = "office_expense"

class PaymentType(str, Enum):
    """DEPRECATED — Use payment_types collection instead."""
    SUPPLIER_PAYMENT = "supplier_payment"
    SUBCONTRACTOR_PAYMENT = "subcontractor_payment"
    LABOUR_PAYMENT = "labour_payment"
    STAFF_SALARY = "staff_salary"
    STAFF_ADVANCE = "staff_advance"
    STAFF_REIMBURSEMENT = "staff_reimbursement"
    INTEREST_PAYMENT = "interest_payment"
    LOAN_REPAYMENT = "loan_repayment"
    OFFICE_EXPENSE = "office_expense"

# Base Models
class Company(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    name: str
    code: str  # 4-digit code
    phone: str
    address: Optional[str] = None
    gstin: Optional[str] = None
    pan: Optional[str] = None
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class Permission(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    code: str  # e.g., "challan_create", "bill_approve"
    name: str
    description: Optional[str] = None
    module: str  # e.g., "challan", "bill", "payment"

class Designation(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    name: str  # e.g., "Site Supervisor", "Accounts Manager"
    description: Optional[str] = None
    is_admin: bool = False
    permissions: List[str] = []  # List of permission codes
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    phone: str
    password_hash: str
    name: str
    email: Optional[str] = None
    designation_id: Optional[str] = None
    assigned_site_ids: List[str] = []  # Sites this user can access
    status: UserStatus = UserStatus.PENDING
    is_owner: bool = False
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None

class Project(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    name: str
    code: str
    description: Optional[str] = None
    client_name: Optional[str] = None
    work_order_no: Optional[str] = None
    work_order_value: Optional[float] = None
    start_date: Optional[datetime] = None
    expected_end_date: Optional[datetime] = None
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class Site(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    project_id: str
    name: str
    code: str
    address: Optional[str] = None
    is_office: bool = False  # True for OFFICE site
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class Party(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    party_type: PartyType
    name: str
    code: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    gstin: Optional[str] = None
    pan: Optional[str] = None
    bank_name: Optional[str] = None
    bank_account_no: Optional[str] = None
    bank_ifsc: Optional[str] = None
    opening_balance: float = 0.0
    opening_balance_type: str = "cr"  # cr = credit (we owe), dr = debit (they owe)
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class Item(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    name: str
    code: Optional[str] = None
    unit: str  # e.g., "kg", "nos", "sqm"
    hsn_code: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class BankAccount(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    bank_name: str
    account_name: str
    account_no: str
    ifsc_code: str
    branch: Optional[str] = None
    opening_balance: float = 0.0
    opening_balance_date: Optional[datetime] = None
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

# Line Items
class ChallanLineItem(BaseModel):
    item_id: Optional[str] = None
    item_name: str
    unit: str = "nos"
    quantity: float = 0.0
    rate: float = 0.0
    amount: float = 0.0
    remarks: Optional[str] = None

class BillLineItem(BaseModel):
    item_id: Optional[str] = None
    item_name: str
    description: Optional[str] = None
    unit: str = "nos"
    quantity: float = 0.0
    rate: float = 0.0
    amount: float = 0.0
    tax_percent: float = 0.0
    tax_amount: float = 0.0
    total_amount: float = 0.0

# Transaction Models
class Challan(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    challan_no: str
    challan_date: datetime
    site_id: str
    project_id: str
    party_id: Optional[str] = None
    party_type: PartyType = PartyType.SUPPLIER
    vehicle_no: Optional[str] = None
    line_items: List[ChallanLineItem] = []
    total_amount: float = 0.0
    remarks: Optional[str] = None
    attachments: List[str] = []  # file paths
    status: ChallanStatus = ChallanStatus.DRAFT
    checked_status: CheckedStatus = CheckedStatus.UNCHECKED
    checked_by: Optional[str] = None
    checked_at: Optional[datetime] = None
    checker_comment: Optional[str] = None
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_by: Optional[str] = None
    updated_at: datetime = Field(default_factory=utc_now)

class Bill(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    bill_no: str
    bill_date: datetime
    bill_type: VoucherType
    site_id: str
    project_id: str
    party_id: str
    party_type: PartyType
    source_challan_id: Optional[str] = None  # Linked challan
    line_items: List[BillLineItem] = []
    subtotal: float = 0.0
    tax_amount: float = 0.0
    total_amount: float = 0.0
    due_date: Optional[datetime] = None
    remarks: Optional[str] = None
    attachments: List[str] = []
    checked_status: CheckedStatus = CheckedStatus.UNCHECKED
    checked_by: Optional[str] = None
    checked_at: Optional[datetime] = None
    checker_comment: Optional[str] = None
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_by: Optional[str] = None
    updated_at: datetime = Field(default_factory=utc_now)

class Payment(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    payment_no: str
    payment_date: datetime
    payment_type: PaymentType
    site_id: str
    project_id: str
    party_id: str
    party_type: PartyType
    bank_account_id: Optional[str] = None
    is_cash: bool = False
    amount: float = 0.0
    reference_no: Optional[str] = None  # Cheque/NEFT ref
    bill_references: List[str] = []  # Linked bill IDs
    remarks: Optional[str] = None
    attachments: List[str] = []
    checked_status: CheckedStatus = CheckedStatus.UNCHECKED
    checked_by: Optional[str] = None
    checked_at: Optional[datetime] = None
    checker_comment: Optional[str] = None
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_by: Optional[str] = None
    updated_at: datetime = Field(default_factory=utc_now)

class Expense(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    expense_no: str
    expense_date: datetime
    site_id: str
    project_id: str
    category: str
    description: str
    party_id: Optional[str] = None
    bank_account_id: Optional[str] = None
    is_cash: bool = True
    amount: float = 0.0
    remarks: Optional[str] = None
    attachments: List[str] = []
    checked_status: CheckedStatus = CheckedStatus.UNCHECKED
    checked_by: Optional[str] = None
    checked_at: Optional[datetime] = None
    checker_comment: Optional[str] = None
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_by: Optional[str] = None
    updated_at: datetime = Field(default_factory=utc_now)

class GovtReceipt(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    receipt_no: str
    receipt_date: datetime
    site_id: str
    project_id: str
    ra_bill_no: Optional[str] = None
    gross_amount: float = 0.0
    tds_deduction: float = 0.0
    gst_deduction: float = 0.0
    retention_deduction: float = 0.0
    other_deduction: float = 0.0
    net_amount: float = 0.0
    payment_mode: str = "cheque"  # cheque/neft
    cheque_no: Optional[str] = None
    bank_account_id: Optional[str] = None
    remarks: Optional[str] = None
    attachments: List[str] = []
    checked_status: CheckedStatus = CheckedStatus.UNCHECKED
    checked_by: Optional[str] = None
    checked_at: Optional[datetime] = None
    checker_comment: Optional[str] = None
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_by: Optional[str] = None
    updated_at: datetime = Field(default_factory=utc_now)

class Loan(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    loan_no: str
    lender_party_id: str
    principal_amount: float = 0.0
    interest_rate: float = 0.0  # Annual percentage
    start_date: datetime
    end_date: Optional[datetime] = None
    repayment_terms: Optional[str] = None
    bank_account_id: Optional[str] = None
    status: str = "active"
    remarks: Optional[str] = None
    checked_status: CheckedStatus = CheckedStatus.UNCHECKED
    checked_by: Optional[str] = None
    checked_at: Optional[datetime] = None
    checker_comment: Optional[str] = None
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_by: Optional[str] = None
    updated_at: datetime = Field(default_factory=utc_now)

class InterestEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    loan_id: str
    entry_no: str
    period_start: datetime
    period_end: datetime
    principal_outstanding: float = 0.0
    interest_amount: float = 0.0
    is_paid: bool = False
    payment_id: Optional[str] = None
    checked_status: CheckedStatus = CheckedStatus.UNCHECKED
    checked_by: Optional[str] = None
    checked_at: Optional[datetime] = None
    checker_comment: Optional[str] = None
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_by: Optional[str] = None
    updated_at: datetime = Field(default_factory=utc_now)

# Cash/Advance Management
class StaffAdvance(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    advance_no: str
    advance_date: datetime
    staff_party_id: str
    amount: float = 0.0
    bank_account_id: Optional[str] = None
    is_cash: bool = True
    purpose: Optional[str] = None
    status: str = "outstanding"  # outstanding, settled, partially_settled
    settled_amount: float = 0.0
    remarks: Optional[str] = None
    checked_status: CheckedStatus = CheckedStatus.UNCHECKED
    checked_by: Optional[str] = None
    checked_at: Optional[datetime] = None
    checker_comment: Optional[str] = None
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_by: Optional[str] = None
    updated_at: datetime = Field(default_factory=utc_now)

class SiteCashAllocation(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    allocation_no: str
    allocation_date: datetime
    from_staff_party_id: str
    to_site_id: str
    amount: float = 0.0
    remarks: Optional[str] = None
    checked_status: CheckedStatus = CheckedStatus.UNCHECKED
    checked_by: Optional[str] = None
    checked_at: Optional[datetime] = None
    checker_comment: Optional[str] = None
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_by: Optional[str] = None
    updated_at: datetime = Field(default_factory=utc_now)

# Audit Log
class AuditLog(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    entity_type: str  # e.g., "challan", "bill", "payment"
    entity_id: str
    action: str  # e.g., "create", "update", "delete"
    user_id: str
    user_name: str
    before_data: Optional[dict] = None
    after_data: Optional[dict] = None
    changes: Optional[dict] = None
    ip_address: Optional[str] = None
    created_at: datetime = Field(default_factory=utc_now)

# Number Series
class NumberSeries(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    series_type: str  # challan, bill, payment, etc.
    prefix: str
    current_number: int = 0
    financial_year: str  # e.g., "2024-25"



# ==================== Smart Masters & Mappings ====================

class UnitOfMeasurement(BaseModel):
    """Standard units of measurement"""
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    name: str  # e.g., "Kilogram", "Bags", "Cubic Meter"
    symbol: str  # e.g., "Kg", "Bags", "Cum"
    unit_type: str  # weight, volume, count, length, area
    conversion_factor: float = 1.0  # relative to base unit
    base_unit_id: Optional[str] = None  # for conversion
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class ItemCategory(BaseModel):
    """Item categories for grouping materials"""
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    name: str  # e.g., "Cement", "Steel", "Sand", "Electrical"
    code: Optional[str] = None
    parent_id: Optional[str] = None  # for sub-categories
    description: Optional[str] = None
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class ItemUnitMapping(BaseModel):
    """Valid units for each item"""
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    item_id: str
    unit_id: str
    is_primary: bool = False  # default unit for this item
    conversion_factor: float = 1.0  # to primary unit
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)

class ItemSupplierMapping(BaseModel):
    """Which suppliers supply which items with rates"""
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    item_id: str
    supplier_party_id: str  # party with type=supplier
    unit_id: Optional[str] = None
    last_rate: float = 0.0
    min_order_qty: float = 0.0
    lead_time_days: int = 0
    is_preferred: bool = False
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class RateContract(BaseModel):
    """Pre-negotiated rates with suppliers"""
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    contract_no: str
    supplier_party_id: str
    item_id: str
    unit_id: str
    rate: float
    valid_from: datetime
    valid_to: datetime
    min_qty: float = 0.0
    max_qty: Optional[float] = None
    terms: Optional[str] = None
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class SitePartyMapping(BaseModel):
    """Which parties are associated with which sites"""
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    site_id: str
    party_id: str
    relationship: str  # supplier, subcontractor, labour_contractor
    is_active: bool = True
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)

class ExpenseCategory(BaseModel):
    """Standard expense categories"""
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    name: str  # e.g., "Fuel", "Travel", "Repairs"
    code: Optional[str] = None
    parent_id: Optional[str] = None
    is_reimbursable: bool = False
    requires_approval: bool = False
    gl_code: Optional[str] = None  # for accounting
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class Vehicle(BaseModel):
    """Company or registered vehicles"""
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    vehicle_no: str
    vehicle_type: str  # truck, tipper, jcb, mixer
    owner_type: str  # own, hired
    owner_party_id: Optional[str] = None  # if hired, link to party
    capacity: Optional[str] = None
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class LabourCategory(BaseModel):
    """Types of labour with standard rates"""
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    name: str  # Mistry, Helper, Operator, Welder
    code: Optional[str] = None
    daily_rate: float = 0.0
    overtime_rate: float = 0.0
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class Equipment(BaseModel):
    """Company equipment/machinery"""
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    name: str  # JCB, Concrete Mixer, Vibrator
    code: Optional[str] = None
    equipment_type: str  # heavy, light, tools
    owner_type: str  # own, hired
    owner_party_id: Optional[str] = None
    hourly_rate: float = 0.0
    daily_rate: float = 0.0
    current_site_id: Optional[str] = None
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class CostCenter(BaseModel):
    """Cost centers for expense categorization"""
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    name: str
    code: str
    site_id: Optional[str] = None
    parent_id: Optional[str] = None
    budget: float = 0.0
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)

class HSNCode(BaseModel):
    """GST HSN codes master"""
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    code: str  # e.g., "2523", "7213"
    description: str
    gst_rate: float = 18.0
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)

class Department(BaseModel):
    """Organizational departments"""
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=generate_id)
    company_id: str
    name: str  # Accounts, Procurement, Site Operations
    code: Optional[str] = None
    head_user_id: Optional[str] = None
    status: str = "active"
    created_by: str
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
