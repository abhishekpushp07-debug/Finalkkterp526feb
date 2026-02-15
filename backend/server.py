"""
Main FastAPI Application for Construction ERP
"""
from fastapi import FastAPI, APIRouter, HTTPException, Depends, Query, UploadFile, File, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Any
from datetime import datetime, timezone, timedelta
import uuid
import shutil

from models import (
    Company, User, UserStatus, Permission, Designation,
    Project, Site, Party, PartyType, Item, BankAccount,
    Challan, ChallanStatus, ChallanLineItem, CheckedStatus,
    Bill, BillLineItem, VoucherType, Payment, PaymentType,
    Expense, GovtReceipt, Loan, InterestEntry,
    StaffAdvance, SiteCashAllocation, AuditLog, NumberSeries
)
from auth import (
    hash_password, verify_password, create_access_token, decode_access_token,
    DEFAULT_PERMISSIONS, DEFAULT_DESIGNATIONS, check_permission
)

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create upload directory
UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

# Create the main app
app = FastAPI(title="Construction ERP API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer(auto_error=False)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ==================== Helper Functions ====================

def serialize_doc(doc: dict) -> dict:
    """Remove MongoDB _id and convert datetime to ISO string"""
    if doc is None:
        return None
    result = {k: v for k, v in doc.items() if k != "_id"}
    for key, value in result.items():
        if isinstance(value, datetime):
            result[key] = value.isoformat()
    return result

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """Get current authenticated user"""
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    token = credentials.credentials
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    user = await db.users.find_one({"id": payload.get("user_id")}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    if user.get("status") != "approved":
        raise HTTPException(status_code=403, detail="User not approved")
    
    # Get designation permissions
    permissions = []
    if user.get("designation_id"):
        designation = await db.designations.find_one({"id": user["designation_id"]}, {"_id": 0})
        if designation:
            permissions = designation.get("permissions", [])
            user["is_admin"] = designation.get("is_admin", False)
    
    if user.get("is_owner"):
        user["is_admin"] = True
        # Owner has all permissions
        permissions = [p["code"] for p in DEFAULT_PERMISSIONS]
    
    user["permissions"] = permissions
    return user

def require_permission(permission: str):
    """Dependency to check if user has required permission"""
    async def check(user: dict = Depends(get_current_user)):
        if user.get("is_admin") or user.get("is_owner"):
            return user
        if permission not in user.get("permissions", []):
            raise HTTPException(status_code=403, detail=f"Permission denied: {permission}")
        return user
    return check

async def get_next_number(company_id: str, series_type: str, prefix: str = "") -> str:
    """Get next number in series"""
    fy = get_financial_year()
    series = await db.number_series.find_one({
        "company_id": company_id,
        "series_type": series_type,
        "financial_year": fy
    }, {"_id": 0})
    
    if not series:
        series = {
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            "series_type": series_type,
            "prefix": prefix,
            "current_number": 0,
            "financial_year": fy
        }
        await db.number_series.insert_one(series)
    
    new_number = series["current_number"] + 1
    await db.number_series.update_one(
        {"company_id": company_id, "series_type": series_type, "financial_year": fy},
        {"$set": {"current_number": new_number}}
    )
    
    return f"{prefix}{new_number:05d}/{fy}"

def get_financial_year() -> str:
    """Get current financial year (April to March)"""
    today = datetime.now(timezone.utc)
    if today.month >= 4:
        return f"{today.year}-{str(today.year + 1)[-2:]}"
    else:
        return f"{today.year - 1}-{str(today.year)[-2:]}"

async def create_audit_log(company_id: str, entity_type: str, entity_id: str, 
                          action: str, user_id: str, user_name: str,
                          before_data: dict = None, after_data: dict = None):
    """Create audit log entry"""
    changes = None
    if before_data and after_data:
        changes = {}
        for key in set(list(before_data.keys()) + list(after_data.keys())):
            if before_data.get(key) != after_data.get(key):
                changes[key] = {"before": before_data.get(key), "after": after_data.get(key)}
    
    log = {
        "id": str(uuid.uuid4()),
        "company_id": company_id,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "action": action,
        "user_id": user_id,
        "user_name": user_name,
        "before_data": before_data,
        "after_data": after_data,
        "changes": changes,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.audit_logs.insert_one(log)

# ==================== Request/Response Models ====================

class CompanySignupRequest(BaseModel):
    company_name: str
    phone: str
    password: str
    owner_name: str

class EmployeeSignupRequest(BaseModel):
    company_code: str
    phone: str
    password: str
    name: str

class LoginRequest(BaseModel):
    company_code: str
    phone: str
    password: str

class ApproveUserRequest(BaseModel):
    user_id: str
    designation_id: str
    assigned_site_ids: List[str] = []

class DesignationRequest(BaseModel):
    name: str
    description: Optional[str] = None
    is_admin: bool = False
    permissions: List[str] = []

class ProjectRequest(BaseModel):
    name: str
    code: str
    description: Optional[str] = None
    client_name: Optional[str] = None
    work_order_no: Optional[str] = None
    work_order_value: Optional[float] = None
    start_date: Optional[str] = None
    expected_end_date: Optional[str] = None

class SiteRequest(BaseModel):
    project_id: str
    name: str
    code: str
    address: Optional[str] = None
    is_office: bool = False

class PartyRequest(BaseModel):
    party_type: str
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
    opening_balance_type: str = "cr"

class ItemRequest(BaseModel):
    name: str
    code: Optional[str] = None
    unit: str
    hsn_code: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None

class BankAccountRequest(BaseModel):
    bank_name: str
    account_name: str
    account_no: str
    ifsc_code: str
    branch: Optional[str] = None
    opening_balance: float = 0.0

class ChallanLineRequest(BaseModel):
    item_id: Optional[str] = None
    item_name: str
    unit: str = "nos"
    quantity: float = 0.0
    rate: float = 0.0
    amount: float = 0.0
    remarks: Optional[str] = None

class ChallanRequest(BaseModel):
    challan_date: str
    site_id: str
    party_id: Optional[str] = None
    party_type: str = "supplier"
    vehicle_no: Optional[str] = None
    line_items: List[ChallanLineRequest] = []
    remarks: Optional[str] = None

class BillLineRequest(BaseModel):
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

class BillRequest(BaseModel):
    bill_date: str
    bill_type: str
    site_id: str
    party_id: str
    party_type: str
    source_challan_id: Optional[str] = None
    line_items: List[BillLineRequest] = []
    subtotal: float = 0.0
    tax_amount: float = 0.0
    total_amount: float = 0.0
    due_date: Optional[str] = None
    remarks: Optional[str] = None

class PaymentRequest(BaseModel):
    payment_date: str
    payment_type: str
    site_id: str
    party_id: str
    party_type: str
    bank_account_id: Optional[str] = None
    is_cash: bool = False
    amount: float
    reference_no: Optional[str] = None
    bill_references: List[str] = []
    remarks: Optional[str] = None

class ExpenseRequest(BaseModel):
    expense_date: str
    site_id: str
    category: str
    description: str
    party_id: Optional[str] = None
    bank_account_id: Optional[str] = None
    is_cash: bool = True
    amount: float
    remarks: Optional[str] = None

class GovtReceiptRequest(BaseModel):
    receipt_date: str
    site_id: str
    ra_bill_no: Optional[str] = None
    gross_amount: float
    tds_deduction: float = 0.0
    gst_deduction: float = 0.0
    retention_deduction: float = 0.0
    other_deduction: float = 0.0
    net_amount: float
    payment_mode: str = "cheque"
    cheque_no: Optional[str] = None
    bank_account_id: Optional[str] = None
    remarks: Optional[str] = None

class CheckRequest(BaseModel):
    checked_status: str  # checked, rejected
    comment: Optional[str] = None

class LoanRequest(BaseModel):
    lender_party_id: str
    principal_amount: float
    interest_rate: float
    start_date: str
    end_date: Optional[str] = None
    repayment_terms: Optional[str] = None
    bank_account_id: Optional[str] = None
    remarks: Optional[str] = None

class StaffAdvanceRequest(BaseModel):
    advance_date: str
    staff_party_id: str
    amount: float
    bank_account_id: Optional[str] = None
    is_cash: bool = True
    purpose: Optional[str] = None
    remarks: Optional[str] = None

# ==================== Auth Routes ====================

@api_router.post("/auth/signup/company")
async def signup_company(request: CompanySignupRequest):
    """Owner creates a new company"""
    # Generate 4-digit code
    import random
    code = str(random.randint(1000, 9999))
    
    # Check if code already exists
    while await db.companies.find_one({"code": code}):
        code = str(random.randint(1000, 9999))
    
    # Check if phone already used
    existing = await db.users.find_one({"phone": request.phone})
    if existing:
        raise HTTPException(status_code=400, detail="Phone number already registered")
    
    # Create company
    company = {
        "id": str(uuid.uuid4()),
        "name": request.company_name,
        "code": code,
        "phone": request.phone,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.companies.insert_one(company)
    
    # Create default permissions for company
    for perm in DEFAULT_PERMISSIONS:
        perm_doc = {
            "id": str(uuid.uuid4()),
            "company_id": company["id"],
            **perm
        }
        await db.permissions.insert_one(perm_doc)
    
    # Create default designations for company
    for desig in DEFAULT_DESIGNATIONS:
        desig_doc = {
            "id": str(uuid.uuid4()),
            "company_id": company["id"],
            "name": desig["name"],
            "description": desig["description"],
            "is_admin": desig["is_admin"],
            "permissions": desig["permissions"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.designations.insert_one(desig_doc)
    
    # Get Super Admin designation
    super_admin = await db.designations.find_one({
        "company_id": company["id"],
        "name": "Super Admin"
    }, {"_id": 0})
    
    # Create owner user
    user = {
        "id": str(uuid.uuid4()),
        "company_id": company["id"],
        "phone": request.phone,
        "password_hash": hash_password(request.password),
        "name": request.owner_name,
        "designation_id": super_admin["id"] if super_admin else None,
        "assigned_site_ids": [],
        "status": "approved",
        "is_owner": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(user)
    
    # Create OFFICE site
    office_project = {
        "id": str(uuid.uuid4()),
        "company_id": company["id"],
        "name": "Head Office",
        "code": "HO",
        "description": "Central Office",
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.projects.insert_one(office_project)
    
    office_site = {
        "id": str(uuid.uuid4()),
        "company_id": company["id"],
        "project_id": office_project["id"],
        "name": "OFFICE",
        "code": "OFFICE",
        "is_office": True,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.sites.insert_one(office_site)
    
    # Create token
    token = create_access_token({"user_id": user["id"], "company_id": company["id"]})
    
    return {
        "message": "Company created successfully",
        "company_code": code,
        "token": token,
        "user": {
            "id": user["id"],
            "name": user["name"],
            "phone": user["phone"],
            "is_owner": True
        }
    }

@api_router.post("/auth/signup/employee")
async def signup_employee(request: EmployeeSignupRequest):
    """Employee signs up with company code"""
    # Find company by code
    company = await db.companies.find_one({"code": request.company_code}, {"_id": 0})
    if not company:
        raise HTTPException(status_code=404, detail="Invalid company code")
    
    # Check if phone already registered in this company
    existing = await db.users.find_one({
        "company_id": company["id"],
        "phone": request.phone
    })
    if existing:
        raise HTTPException(status_code=400, detail="Phone number already registered in this company")
    
    # Create user with pending status
    user = {
        "id": str(uuid.uuid4()),
        "company_id": company["id"],
        "phone": request.phone,
        "password_hash": hash_password(request.password),
        "name": request.name,
        "designation_id": None,
        "assigned_site_ids": [],
        "status": "pending",
        "is_owner": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(user)
    
    return {
        "message": "Registration successful. Please wait for admin approval.",
        "user_id": user["id"],
        "status": "pending"
    }

@api_router.post("/auth/login")
async def login(request: LoginRequest):
    """Login with company code, phone, and password"""
    # Find company
    company = await db.companies.find_one({"code": request.company_code}, {"_id": 0})
    if not company:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Find user
    user = await db.users.find_one({
        "company_id": company["id"],
        "phone": request.phone
    }, {"_id": 0})
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not verify_password(request.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if user["status"] == "pending":
        raise HTTPException(status_code=403, detail="Your account is pending approval")
    
    if user["status"] == "rejected":
        raise HTTPException(status_code=403, detail="Your account has been rejected")
    
    if user["status"] == "suspended":
        raise HTTPException(status_code=403, detail="Your account has been suspended")
    
    # Get designation details
    designation = None
    permissions = []
    if user.get("designation_id"):
        designation = await db.designations.find_one({"id": user["designation_id"]}, {"_id": 0})
        if designation:
            permissions = designation.get("permissions", [])
    
    if user.get("is_owner"):
        permissions = [p["code"] for p in DEFAULT_PERMISSIONS]
    
    token = create_access_token({"user_id": user["id"], "company_id": company["id"]})
    
    return {
        "token": token,
        "user": {
            "id": user["id"],
            "name": user["name"],
            "phone": user["phone"],
            "is_owner": user.get("is_owner", False),
            "is_admin": designation.get("is_admin", False) if designation else user.get("is_owner", False),
            "designation": designation["name"] if designation else ("Owner" if user.get("is_owner") else None),
            "permissions": permissions,
            "assigned_site_ids": user.get("assigned_site_ids", [])
        },
        "company": {
            "id": company["id"],
            "name": company["name"],
            "code": company["code"]
        }
    }

@api_router.get("/auth/me")
async def get_me(user: dict = Depends(get_current_user)):
    """Get current user info"""
    company = await db.companies.find_one({"id": user["company_id"]}, {"_id": 0})
    designation = None
    if user.get("designation_id"):
        designation = await db.designations.find_one({"id": user["designation_id"]}, {"_id": 0})
    
    return {
        "user": {
            "id": user["id"],
            "name": user["name"],
            "phone": user["phone"],
            "is_owner": user.get("is_owner", False),
            "is_admin": user.get("is_admin", False),
            "designation": designation["name"] if designation else ("Owner" if user.get("is_owner") else None),
            "permissions": user.get("permissions", []),
            "assigned_site_ids": user.get("assigned_site_ids", [])
        },
        "company": serialize_doc(company) if company else None
    }

# ==================== User Management Routes ====================

@api_router.get("/users/pending")
async def get_pending_users(user: dict = Depends(require_permission("user_approve"))):
    """Get list of pending users"""
    users = await db.users.find({
        "company_id": user["company_id"],
        "status": "pending"
    }, {"_id": 0, "password_hash": 0}).to_list(100)
    return {"users": users}

@api_router.get("/users")
async def get_users(
    status: Optional[str] = None,
    user: dict = Depends(require_permission("user_manage"))
):
    """Get all users"""
    query = {"company_id": user["company_id"]}
    if status:
        query["status"] = status
    
    users = await db.users.find(query, {"_id": 0, "password_hash": 0}).to_list(500)
    
    # Add designation names
    for u in users:
        if u.get("designation_id"):
            desig = await db.designations.find_one({"id": u["designation_id"]}, {"_id": 0})
            u["designation_name"] = desig["name"] if desig else None
    
    return {"users": users}

@api_router.post("/users/approve")
async def approve_user(request: ApproveUserRequest, user: dict = Depends(require_permission("user_approve"))):
    """Approve a pending user and assign designation"""
    target_user = await db.users.find_one({
        "id": request.user_id,
        "company_id": user["company_id"]
    }, {"_id": 0})
    
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    designation = await db.designations.find_one({
        "id": request.designation_id,
        "company_id": user["company_id"]
    }, {"_id": 0})
    
    if not designation:
        raise HTTPException(status_code=404, detail="Designation not found")
    
    await db.users.update_one(
        {"id": request.user_id},
        {"$set": {
            "status": "approved",
            "designation_id": request.designation_id,
            "assigned_site_ids": request.assigned_site_ids,
            "approved_by": user["id"],
            "approved_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"message": "User approved successfully"}

@api_router.post("/users/{user_id}/reject")
async def reject_user(user_id: str, user: dict = Depends(require_permission("user_approve"))):
    """Reject a pending user"""
    result = await db.users.update_one(
        {"id": user_id, "company_id": user["company_id"]},
        {"$set": {"status": "rejected", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User rejected"}

@api_router.put("/users/{user_id}")
async def update_user(
    user_id: str,
    designation_id: Optional[str] = None,
    assigned_site_ids: Optional[List[str]] = None,
    status: Optional[str] = None,
    user: dict = Depends(require_permission("user_manage"))
):
    """Update user details"""
    update_data = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if designation_id:
        update_data["designation_id"] = designation_id
    if assigned_site_ids is not None:
        update_data["assigned_site_ids"] = assigned_site_ids
    if status:
        update_data["status"] = status
    
    result = await db.users.update_one(
        {"id": user_id, "company_id": user["company_id"]},
        {"$set": update_data}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User updated"}

# ==================== Designation Routes ====================

@api_router.get("/designations")
async def get_designations(user: dict = Depends(get_current_user)):
    """Get all designations"""
    designations = await db.designations.find(
        {"company_id": user["company_id"]},
        {"_id": 0}
    ).to_list(100)
    return {"designations": designations}

@api_router.post("/designations")
async def create_designation(request: DesignationRequest, user: dict = Depends(require_permission("designation_manage"))):
    """Create new designation"""
    designation = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "name": request.name,
        "description": request.description,
        "is_admin": request.is_admin,
        "permissions": request.permissions,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.designations.insert_one(designation)
    return {"message": "Designation created", "designation": serialize_doc(designation)}

@api_router.put("/designations/{designation_id}")
async def update_designation(
    designation_id: str,
    request: DesignationRequest,
    user: dict = Depends(require_permission("designation_manage"))
):
    """Update designation"""
    result = await db.designations.update_one(
        {"id": designation_id, "company_id": user["company_id"]},
        {"$set": {
            "name": request.name,
            "description": request.description,
            "is_admin": request.is_admin,
            "permissions": request.permissions,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Designation not found")
    return {"message": "Designation updated"}

@api_router.get("/permissions")
async def get_permissions(user: dict = Depends(get_current_user)):
    """Get all available permissions"""
    permissions = await db.permissions.find(
        {"company_id": user["company_id"]},
        {"_id": 0}
    ).to_list(100)
    return {"permissions": permissions}

# ==================== Project Routes ====================

@api_router.get("/projects")
async def get_projects(user: dict = Depends(get_current_user)):
    """Get all projects"""
    projects = await db.projects.find(
        {"company_id": user["company_id"]},
        {"_id": 0}
    ).to_list(500)
    return {"projects": projects}

@api_router.post("/projects")
async def create_project(request: ProjectRequest, user: dict = Depends(require_permission("master_project"))):
    """Create new project"""
    project = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "name": request.name,
        "code": request.code,
        "description": request.description,
        "client_name": request.client_name,
        "work_order_no": request.work_order_no,
        "work_order_value": request.work_order_value,
        "start_date": request.start_date,
        "expected_end_date": request.expected_end_date,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.projects.insert_one(project)
    await create_audit_log(user["company_id"], "project", project["id"], "create", user["id"], user["name"], after_data=project)
    return {"message": "Project created", "project": serialize_doc(project)}

@api_router.put("/projects/{project_id}")
async def update_project(project_id: str, request: ProjectRequest, user: dict = Depends(require_permission("master_project"))):
    """Update project"""
    before = await db.projects.find_one({"id": project_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before:
        raise HTTPException(status_code=404, detail="Project not found")
    
    update_data = {
        "name": request.name,
        "code": request.code,
        "description": request.description,
        "client_name": request.client_name,
        "work_order_no": request.work_order_no,
        "work_order_value": request.work_order_value,
        "start_date": request.start_date,
        "expected_end_date": request.expected_end_date,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.projects.update_one({"id": project_id}, {"$set": update_data})
    after = {**before, **update_data}
    await create_audit_log(user["company_id"], "project", project_id, "update", user["id"], user["name"], before, after)
    return {"message": "Project updated"}

# ==================== Site Routes ====================

@api_router.get("/sites")
async def get_sites(
    project_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get all sites"""
    query = {"company_id": user["company_id"]}
    if project_id:
        query["project_id"] = project_id
    
    # If user has assigned sites and is not admin, filter by assigned sites
    if not user.get("is_admin") and not user.get("is_owner") and user.get("assigned_site_ids"):
        query["id"] = {"$in": user["assigned_site_ids"]}
    
    sites = await db.sites.find(query, {"_id": 0}).to_list(500)
    
    # Add project names
    for site in sites:
        project = await db.projects.find_one({"id": site["project_id"]}, {"_id": 0})
        site["project_name"] = project["name"] if project else None
    
    return {"sites": sites}

@api_router.post("/sites")
async def create_site(request: SiteRequest, user: dict = Depends(require_permission("master_site"))):
    """Create new site"""
    # Verify project exists
    project = await db.projects.find_one({"id": request.project_id, "company_id": user["company_id"]})
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    site = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "project_id": request.project_id,
        "name": request.name,
        "code": request.code,
        "address": request.address,
        "is_office": request.is_office,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.sites.insert_one(site)
    await create_audit_log(user["company_id"], "site", site["id"], "create", user["id"], user["name"], after_data=site)
    return {"message": "Site created", "site": serialize_doc(site)}

@api_router.put("/sites/{site_id}")
async def update_site(site_id: str, request: SiteRequest, user: dict = Depends(require_permission("master_site"))):
    """Update site"""
    before = await db.sites.find_one({"id": site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before:
        raise HTTPException(status_code=404, detail="Site not found")
    
    update_data = {
        "project_id": request.project_id,
        "name": request.name,
        "code": request.code,
        "address": request.address,
        "is_office": request.is_office,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.sites.update_one({"id": site_id}, {"$set": update_data})
    return {"message": "Site updated"}

# ==================== Party Routes ====================

@api_router.get("/parties")
async def get_parties(
    party_type: Optional[str] = None,
    search: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get all parties"""
    query = {"company_id": user["company_id"], "status": "active"}
    if party_type:
        query["party_type"] = party_type
    
    parties = await db.parties.find(query, {"_id": 0}).to_list(1000)
    
    if search:
        search_lower = search.lower()
        parties = [p for p in parties if search_lower in p["name"].lower()]
    
    return {"parties": parties}

@api_router.get("/parties/{party_id}")
async def get_party(party_id: str, user: dict = Depends(get_current_user)):
    """Get party details"""
    party = await db.parties.find_one({"id": party_id, "company_id": user["company_id"]}, {"_id": 0})
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")
    return {"party": party}

@api_router.post("/parties")
async def create_party(request: PartyRequest, user: dict = Depends(require_permission("master_party"))):
    """Create new party"""
    party = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "party_type": request.party_type,
        "name": request.name,
        "code": request.code,
        "phone": request.phone,
        "email": request.email,
        "address": request.address,
        "gstin": request.gstin,
        "pan": request.pan,
        "bank_name": request.bank_name,
        "bank_account_no": request.bank_account_no,
        "bank_ifsc": request.bank_ifsc,
        "opening_balance": request.opening_balance,
        "opening_balance_type": request.opening_balance_type,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.parties.insert_one(party)
    await create_audit_log(user["company_id"], "party", party["id"], "create", user["id"], user["name"], after_data=party)
    return {"message": "Party created", "party": serialize_doc(party)}

@api_router.put("/parties/{party_id}")
async def update_party(party_id: str, request: PartyRequest, user: dict = Depends(require_permission("master_party"))):
    """Update party"""
    before = await db.parties.find_one({"id": party_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before:
        raise HTTPException(status_code=404, detail="Party not found")
    
    update_data = {
        "party_type": request.party_type,
        "name": request.name,
        "code": request.code,
        "phone": request.phone,
        "email": request.email,
        "address": request.address,
        "gstin": request.gstin,
        "pan": request.pan,
        "bank_name": request.bank_name,
        "bank_account_no": request.bank_account_no,
        "bank_ifsc": request.bank_ifsc,
        "opening_balance": request.opening_balance,
        "opening_balance_type": request.opening_balance_type,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.parties.update_one({"id": party_id}, {"$set": update_data})
    return {"message": "Party updated"}

# ==================== Item Routes ====================

@api_router.get("/items")
async def get_items(
    category: Optional[str] = None,
    search: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get all items"""
    query = {"company_id": user["company_id"], "status": "active"}
    if category:
        query["category"] = category
    
    items = await db.items.find(query, {"_id": 0}).to_list(1000)
    
    if search:
        search_lower = search.lower()
        items = [i for i in items if search_lower in i["name"].lower()]
    
    return {"items": items}

@api_router.post("/items")
async def create_item(request: ItemRequest, user: dict = Depends(require_permission("master_item"))):
    """Create new item"""
    item = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "name": request.name,
        "code": request.code,
        "unit": request.unit,
        "hsn_code": request.hsn_code,
        "category": request.category,
        "description": request.description,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.items.insert_one(item)
    return {"message": "Item created", "item": serialize_doc(item)}

@api_router.put("/items/{item_id}")
async def update_item(item_id: str, request: ItemRequest, user: dict = Depends(require_permission("master_item"))):
    """Update item"""
    result = await db.items.update_one(
        {"id": item_id, "company_id": user["company_id"]},
        {"$set": {
            "name": request.name,
            "code": request.code,
            "unit": request.unit,
            "hsn_code": request.hsn_code,
            "category": request.category,
            "description": request.description,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Item not found")
    return {"message": "Item updated"}

# ==================== Bank Account Routes ====================

@api_router.get("/bank-accounts")
async def get_bank_accounts(user: dict = Depends(get_current_user)):
    """Get all bank accounts"""
    accounts = await db.bank_accounts.find(
        {"company_id": user["company_id"], "status": "active"},
        {"_id": 0}
    ).to_list(100)
    return {"bank_accounts": accounts}

@api_router.post("/bank-accounts")
async def create_bank_account(request: BankAccountRequest, user: dict = Depends(require_permission("master_bank"))):
    """Create new bank account"""
    account = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "bank_name": request.bank_name,
        "account_name": request.account_name,
        "account_no": request.account_no,
        "ifsc_code": request.ifsc_code,
        "branch": request.branch,
        "opening_balance": request.opening_balance,
        "status": "active",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.bank_accounts.insert_one(account)
    return {"message": "Bank account created", "bank_account": serialize_doc(account)}

@api_router.put("/bank-accounts/{account_id}")
async def update_bank_account(account_id: str, request: BankAccountRequest, user: dict = Depends(require_permission("master_bank"))):
    """Update bank account"""
    result = await db.bank_accounts.update_one(
        {"id": account_id, "company_id": user["company_id"]},
        {"$set": {
            "bank_name": request.bank_name,
            "account_name": request.account_name,
            "account_no": request.account_no,
            "ifsc_code": request.ifsc_code,
            "branch": request.branch,
            "opening_balance": request.opening_balance,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Bank account not found")
    return {"message": "Bank account updated"}

# ==================== Challan Routes ====================

@api_router.get("/challans")
async def get_challans(
    site_id: Optional[str] = None,
    party_id: Optional[str] = None,
    status: Optional[str] = None,
    checked_status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    page: int = 1,
    limit: int = 50,
    user: dict = Depends(require_permission("challan_view"))
):
    """Get challans with filters"""
    query = {"company_id": user["company_id"]}
    
    if site_id:
        query["site_id"] = site_id
    elif not user.get("is_admin") and not user.get("is_owner") and user.get("assigned_site_ids"):
        query["site_id"] = {"$in": user["assigned_site_ids"]}
    
    if party_id:
        query["party_id"] = party_id
    if status:
        query["status"] = status
    if checked_status:
        query["checked_status"] = checked_status
    if from_date:
        query["challan_date"] = {"$gte": from_date}
    if to_date:
        query.setdefault("challan_date", {})["$lte"] = to_date
    
    skip = (page - 1) * limit
    total = await db.challans.count_documents(query)
    challans = await db.challans.find(query, {"_id": 0}).sort("challan_date", -1).skip(skip).limit(limit).to_list(limit)
    
    # Add site and party names
    for challan in challans:
        site = await db.sites.find_one({"id": challan["site_id"]}, {"_id": 0})
        challan["site_name"] = site["name"] if site else None
        if challan.get("party_id"):
            party = await db.parties.find_one({"id": challan["party_id"]}, {"_id": 0})
            challan["party_name"] = party["name"] if party else None
    
    return {
        "challans": challans,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit
    }

@api_router.get("/challans/{challan_id}")
async def get_challan(challan_id: str, user: dict = Depends(require_permission("challan_view"))):
    """Get challan details"""
    challan = await db.challans.find_one({"id": challan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not challan:
        raise HTTPException(status_code=404, detail="Challan not found")
    
    # Add related data
    site = await db.sites.find_one({"id": challan["site_id"]}, {"_id": 0})
    challan["site_name"] = site["name"] if site else None
    challan["project_name"] = None
    if site:
        project = await db.projects.find_one({"id": site["project_id"]}, {"_id": 0})
        challan["project_name"] = project["name"] if project else None
    
    if challan.get("party_id"):
        party = await db.parties.find_one({"id": challan["party_id"]}, {"_id": 0})
        challan["party_name"] = party["name"] if party else None
    
    return {"challan": challan}

@api_router.post("/challans")
async def create_challan(request: ChallanRequest, user: dict = Depends(require_permission("challan_create"))):
    """Create new challan (site user)"""
    # Verify site access
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    
    # Check site access for non-admin users
    if not user.get("is_admin") and not user.get("is_owner"):
        if user.get("assigned_site_ids") and request.site_id not in user["assigned_site_ids"]:
            raise HTTPException(status_code=403, detail="You don't have access to this site")
    
    challan_no = await get_next_number(user["company_id"], "challan", "CH")
    
    # Calculate total
    total_amount = sum(line.amount for line in request.line_items)
    
    challan = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "challan_no": challan_no,
        "challan_date": request.challan_date,
        "site_id": request.site_id,
        "project_id": site["project_id"],
        "party_id": request.party_id,
        "party_type": request.party_type,
        "vehicle_no": request.vehicle_no,
        "line_items": [line.model_dump() for line in request.line_items],
        "total_amount": total_amount,
        "remarks": request.remarks,
        "attachments": [],
        "status": "submitted",
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.challans.insert_one(challan)
    await create_audit_log(user["company_id"], "challan", challan["id"], "create", user["id"], user["name"], after_data=challan)
    
    return {"message": "Challan created", "challan": serialize_doc(challan)}

@api_router.put("/challans/{challan_id}")
async def update_challan(challan_id: str, request: ChallanRequest, user: dict = Depends(require_permission("challan_edit"))):
    """Update challan (office edit)"""
    before = await db.challans.find_one({"id": challan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before:
        raise HTTPException(status_code=404, detail="Challan not found")
    
    if before["status"] == "converted":
        raise HTTPException(status_code=400, detail="Cannot edit converted challan")
    
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    
    total_amount = sum(line.amount for line in request.line_items)
    
    update_data = {
        "challan_date": request.challan_date,
        "site_id": request.site_id,
        "project_id": site["project_id"],
        "party_id": request.party_id,
        "party_type": request.party_type,
        "vehicle_no": request.vehicle_no,
        "line_items": [line.model_dump() for line in request.line_items],
        "total_amount": total_amount,
        "remarks": request.remarks,
        "status": "office_edited",
        "updated_by": user["id"],
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.challans.update_one({"id": challan_id}, {"$set": update_data})
    after = {**before, **update_data}
    await create_audit_log(user["company_id"], "challan", challan_id, "update", user["id"], user["name"], before, after)
    
    return {"message": "Challan updated"}

@api_router.post("/challans/{challan_id}/approve")
async def approve_challan(challan_id: str, user: dict = Depends(require_permission("challan_approve"))):
    """Approve challan for billing"""
    challan = await db.challans.find_one({"id": challan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not challan:
        raise HTTPException(status_code=404, detail="Challan not found")
    
    if challan["status"] == "converted":
        raise HTTPException(status_code=400, detail="Challan already converted")
    
    await db.challans.update_one(
        {"id": challan_id},
        {"$set": {
            "status": "approved",
            "updated_by": user["id"],
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"message": "Challan approved for billing"}

@api_router.post("/challans/{challan_id}/convert-to-bill")
async def convert_challan_to_bill(challan_id: str, user: dict = Depends(require_permission("challan_convert"))):
    """Convert challan to bill"""
    challan = await db.challans.find_one({"id": challan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not challan:
        raise HTTPException(status_code=404, detail="Challan not found")
    
    if challan["status"] == "converted":
        raise HTTPException(status_code=400, detail="Challan already converted")
    
    # Validate required fields
    if not challan.get("party_id"):
        raise HTTPException(status_code=400, detail="Party is required for conversion")
    if not challan.get("line_items") or len(challan["line_items"]) == 0:
        raise HTTPException(status_code=400, detail="At least one line item is required")
    
    # Create bill from challan
    bill_no = await get_next_number(user["company_id"], "bill", "BILL")
    
    # Convert line items
    bill_lines = []
    subtotal = 0
    for line in challan["line_items"]:
        bill_line = {
            "item_id": line.get("item_id"),
            "item_name": line["item_name"],
            "unit": line.get("unit", "nos"),
            "quantity": line.get("quantity", 0),
            "rate": line.get("rate", 0),
            "amount": line.get("amount", 0),
            "tax_percent": 0,
            "tax_amount": 0,
            "total_amount": line.get("amount", 0)
        }
        bill_lines.append(bill_line)
        subtotal += bill_line["amount"]
    
    # Determine bill type based on party type
    bill_type_map = {
        "supplier": "supplier_bill",
        "subcontractor": "subcontractor_bill",
        "labour_contractor": "labour_bill"
    }
    bill_type = bill_type_map.get(challan.get("party_type", "supplier"), "supplier_bill")
    
    bill = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "bill_no": bill_no,
        "bill_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "bill_type": bill_type,
        "site_id": challan["site_id"],
        "project_id": challan["project_id"],
        "party_id": challan["party_id"],
        "party_type": challan.get("party_type", "supplier"),
        "source_challan_id": challan_id,
        "line_items": bill_lines,
        "subtotal": subtotal,
        "tax_amount": 0,
        "total_amount": subtotal,
        "remarks": f"Converted from Challan {challan['challan_no']}",
        "attachments": challan.get("attachments", []),
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.bills.insert_one(bill)
    
    # Update challan status
    await db.challans.update_one(
        {"id": challan_id},
        {"$set": {
            "status": "converted",
            "updated_by": user["id"],
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    await create_audit_log(user["company_id"], "bill", bill["id"], "create", user["id"], user["name"], after_data=bill)
    
    return {"message": "Challan converted to bill", "bill": serialize_doc(bill)}

# ==================== Bill Routes ====================

@api_router.get("/bills")
async def get_bills(
    site_id: Optional[str] = None,
    party_id: Optional[str] = None,
    bill_type: Optional[str] = None,
    checked_status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    page: int = 1,
    limit: int = 50,
    user: dict = Depends(require_permission("bill_view"))
):
    """Get bills with filters"""
    query = {"company_id": user["company_id"]}
    
    if site_id:
        query["site_id"] = site_id
    if party_id:
        query["party_id"] = party_id
    if bill_type:
        query["bill_type"] = bill_type
    if checked_status:
        query["checked_status"] = checked_status
    if from_date:
        query["bill_date"] = {"$gte": from_date}
    if to_date:
        query.setdefault("bill_date", {})["$lte"] = to_date
    
    skip = (page - 1) * limit
    total = await db.bills.count_documents(query)
    bills = await db.bills.find(query, {"_id": 0}).sort("bill_date", -1).skip(skip).limit(limit).to_list(limit)
    
    # Add site and party names
    for bill in bills:
        site = await db.sites.find_one({"id": bill["site_id"]}, {"_id": 0})
        bill["site_name"] = site["name"] if site else None
        party = await db.parties.find_one({"id": bill["party_id"]}, {"_id": 0})
        bill["party_name"] = party["name"] if party else None
    
    return {
        "bills": bills,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit
    }

@api_router.get("/bills/{bill_id}")
async def get_bill(bill_id: str, user: dict = Depends(require_permission("bill_view"))):
    """Get bill details"""
    bill = await db.bills.find_one({"id": bill_id, "company_id": user["company_id"]}, {"_id": 0})
    if not bill:
        raise HTTPException(status_code=404, detail="Bill not found")
    
    # Add related data
    site = await db.sites.find_one({"id": bill["site_id"]}, {"_id": 0})
    bill["site_name"] = site["name"] if site else None
    party = await db.parties.find_one({"id": bill["party_id"]}, {"_id": 0})
    bill["party_name"] = party["name"] if party else None
    
    # Get source challan if exists
    if bill.get("source_challan_id"):
        challan = await db.challans.find_one({"id": bill["source_challan_id"]}, {"_id": 0})
        bill["source_challan_no"] = challan["challan_no"] if challan else None
    
    return {"bill": bill}

@api_router.post("/bills")
async def create_bill(request: BillRequest, user: dict = Depends(require_permission("bill_create"))):
    """Create new bill (office only)"""
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    
    party = await db.parties.find_one({"id": request.party_id, "company_id": user["company_id"]}, {"_id": 0})
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")
    
    bill_no = await get_next_number(user["company_id"], "bill", "BILL")
    
    bill = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "bill_no": bill_no,
        "bill_date": request.bill_date,
        "bill_type": request.bill_type,
        "site_id": request.site_id,
        "project_id": site["project_id"],
        "party_id": request.party_id,
        "party_type": request.party_type,
        "source_challan_id": request.source_challan_id,
        "line_items": [line.model_dump() for line in request.line_items],
        "subtotal": request.subtotal,
        "tax_amount": request.tax_amount,
        "total_amount": request.total_amount,
        "due_date": request.due_date,
        "remarks": request.remarks,
        "attachments": [],
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.bills.insert_one(bill)
    await create_audit_log(user["company_id"], "bill", bill["id"], "create", user["id"], user["name"], after_data=bill)
    
    return {"message": "Bill created", "bill": serialize_doc(bill)}

@api_router.put("/bills/{bill_id}")
async def update_bill(bill_id: str, request: BillRequest, user: dict = Depends(require_permission("bill_edit"))):
    """Update bill"""
    before = await db.bills.find_one({"id": bill_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before:
        raise HTTPException(status_code=404, detail="Bill not found")
    
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    
    update_data = {
        "bill_date": request.bill_date,
        "bill_type": request.bill_type,
        "site_id": request.site_id,
        "project_id": site["project_id"],
        "party_id": request.party_id,
        "party_type": request.party_type,
        "line_items": [line.model_dump() for line in request.line_items],
        "subtotal": request.subtotal,
        "tax_amount": request.tax_amount,
        "total_amount": request.total_amount,
        "due_date": request.due_date,
        "remarks": request.remarks,
        "updated_by": user["id"],
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.bills.update_one({"id": bill_id}, {"$set": update_data})
    return {"message": "Bill updated"}

# ==================== Payment Routes ====================

@api_router.get("/payments")
async def get_payments(
    site_id: Optional[str] = None,
    party_id: Optional[str] = None,
    payment_type: Optional[str] = None,
    bank_account_id: Optional[str] = None,
    checked_status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    page: int = 1,
    limit: int = 50,
    user: dict = Depends(require_permission("payment_view"))
):
    """Get payments with filters"""
    query = {"company_id": user["company_id"]}
    
    if site_id:
        query["site_id"] = site_id
    if party_id:
        query["party_id"] = party_id
    if payment_type:
        query["payment_type"] = payment_type
    if bank_account_id:
        query["bank_account_id"] = bank_account_id
    if checked_status:
        query["checked_status"] = checked_status
    if from_date:
        query["payment_date"] = {"$gte": from_date}
    if to_date:
        query.setdefault("payment_date", {})["$lte"] = to_date
    
    skip = (page - 1) * limit
    total = await db.payments.count_documents(query)
    payments = await db.payments.find(query, {"_id": 0}).sort("payment_date", -1).skip(skip).limit(limit).to_list(limit)
    
    # Add related names
    for payment in payments:
        site = await db.sites.find_one({"id": payment["site_id"]}, {"_id": 0})
        payment["site_name"] = site["name"] if site else None
        party = await db.parties.find_one({"id": payment["party_id"]}, {"_id": 0})
        payment["party_name"] = party["name"] if party else None
        if payment.get("bank_account_id"):
            bank = await db.bank_accounts.find_one({"id": payment["bank_account_id"]}, {"_id": 0})
            payment["bank_name"] = bank["bank_name"] if bank else None
    
    return {
        "payments": payments,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit
    }

@api_router.get("/payments/{payment_id}")
async def get_payment(payment_id: str, user: dict = Depends(require_permission("payment_view"))):
    """Get payment details"""
    payment = await db.payments.find_one({"id": payment_id, "company_id": user["company_id"]}, {"_id": 0})
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    site = await db.sites.find_one({"id": payment["site_id"]}, {"_id": 0})
    payment["site_name"] = site["name"] if site else None
    party = await db.parties.find_one({"id": payment["party_id"]}, {"_id": 0})
    payment["party_name"] = party["name"] if party else None
    
    return {"payment": payment}

@api_router.post("/payments")
async def create_payment(request: PaymentRequest, user: dict = Depends(require_permission("payment_create"))):
    """Create payment (office only)"""
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    
    party = await db.parties.find_one({"id": request.party_id, "company_id": user["company_id"]}, {"_id": 0})
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")
    
    if not request.is_cash and not request.bank_account_id:
        raise HTTPException(status_code=400, detail="Bank account is required for non-cash payment")
    
    payment_no = await get_next_number(user["company_id"], "payment", "PAY")
    
    payment = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "payment_no": payment_no,
        "payment_date": request.payment_date,
        "payment_type": request.payment_type,
        "site_id": request.site_id,
        "project_id": site["project_id"],
        "party_id": request.party_id,
        "party_type": request.party_type,
        "bank_account_id": request.bank_account_id,
        "is_cash": request.is_cash,
        "amount": request.amount,
        "reference_no": request.reference_no,
        "bill_references": request.bill_references,
        "remarks": request.remarks,
        "attachments": [],
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.payments.insert_one(payment)
    await create_audit_log(user["company_id"], "payment", payment["id"], "create", user["id"], user["name"], after_data=payment)
    
    return {"message": "Payment created", "payment": serialize_doc(payment)}

@api_router.put("/payments/{payment_id}")
async def update_payment(payment_id: str, request: PaymentRequest, user: dict = Depends(require_permission("payment_edit"))):
    """Update payment"""
    before = await db.payments.find_one({"id": payment_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    
    update_data = {
        "payment_date": request.payment_date,
        "payment_type": request.payment_type,
        "site_id": request.site_id,
        "project_id": site["project_id"],
        "party_id": request.party_id,
        "party_type": request.party_type,
        "bank_account_id": request.bank_account_id,
        "is_cash": request.is_cash,
        "amount": request.amount,
        "reference_no": request.reference_no,
        "bill_references": request.bill_references,
        "remarks": request.remarks,
        "updated_by": user["id"],
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.payments.update_one({"id": payment_id}, {"$set": update_data})
    return {"message": "Payment updated"}

# ==================== Expense Routes ====================

@api_router.get("/expenses")
async def get_expenses(
    site_id: Optional[str] = None,
    category: Optional[str] = None,
    checked_status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    page: int = 1,
    limit: int = 50,
    user: dict = Depends(require_permission("expense_view"))
):
    """Get expenses with filters"""
    query = {"company_id": user["company_id"]}
    
    if site_id:
        query["site_id"] = site_id
    if category:
        query["category"] = category
    if checked_status:
        query["checked_status"] = checked_status
    if from_date:
        query["expense_date"] = {"$gte": from_date}
    if to_date:
        query.setdefault("expense_date", {})["$lte"] = to_date
    
    skip = (page - 1) * limit
    total = await db.expenses.count_documents(query)
    expenses = await db.expenses.find(query, {"_id": 0}).sort("expense_date", -1).skip(skip).limit(limit).to_list(limit)
    
    for expense in expenses:
        site = await db.sites.find_one({"id": expense["site_id"]}, {"_id": 0})
        expense["site_name"] = site["name"] if site else None
    
    return {
        "expenses": expenses,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit
    }

@api_router.post("/expenses")
async def create_expense(request: ExpenseRequest, user: dict = Depends(require_permission("expense_create"))):
    """Create expense (office only)"""
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    
    expense_no = await get_next_number(user["company_id"], "expense", "EXP")
    
    expense = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "expense_no": expense_no,
        "expense_date": request.expense_date,
        "site_id": request.site_id,
        "project_id": site["project_id"],
        "category": request.category,
        "description": request.description,
        "party_id": request.party_id,
        "bank_account_id": request.bank_account_id,
        "is_cash": request.is_cash,
        "amount": request.amount,
        "remarks": request.remarks,
        "attachments": [],
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.expenses.insert_one(expense)
    await create_audit_log(user["company_id"], "expense", expense["id"], "create", user["id"], user["name"], after_data=expense)
    
    return {"message": "Expense created", "expense": serialize_doc(expense)}

@api_router.get("/expenses/{expense_id}")
async def get_expense(expense_id: str, user: dict = Depends(require_permission("expense_view"))):
    """Get expense details"""
    expense = await db.expenses.find_one({"id": expense_id, "company_id": user["company_id"]}, {"_id": 0})
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    site = await db.sites.find_one({"id": expense["site_id"]}, {"_id": 0})
    expense["site_name"] = site["name"] if site else None
    return {"expense": expense}

@api_router.put("/expenses/{expense_id}")
async def update_expense(expense_id: str, request: ExpenseRequest, user: dict = Depends(require_permission("expense_create"))):
    """Update expense"""
    before = await db.expenses.find_one({"id": expense_id, "company_id": user["company_id"]}, {"_id": 0})
    if not before:
        raise HTTPException(status_code=404, detail="Expense not found")
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    update_data = {
        "expense_date": request.expense_date, "site_id": request.site_id, "project_id": site["project_id"],
        "category": request.category, "description": request.description, "party_id": request.party_id,
        "bank_account_id": request.bank_account_id, "is_cash": request.is_cash, "amount": request.amount,
        "remarks": request.remarks, "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.expenses.update_one({"id": expense_id}, {"$set": update_data})
    return {"message": "Expense updated"}

# ==================== Government Receipt Routes ====================

@api_router.get("/govt-receipts")
async def get_govt_receipts(
    site_id: Optional[str] = None,
    checked_status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    page: int = 1,
    limit: int = 50,
    user: dict = Depends(require_permission("receipt_view"))
):
    """Get govt receipts with filters"""
    query = {"company_id": user["company_id"]}
    
    if site_id:
        query["site_id"] = site_id
    if checked_status:
        query["checked_status"] = checked_status
    if from_date:
        query["receipt_date"] = {"$gte": from_date}
    if to_date:
        query.setdefault("receipt_date", {})["$lte"] = to_date
    
    skip = (page - 1) * limit
    total = await db.govt_receipts.count_documents(query)
    receipts = await db.govt_receipts.find(query, {"_id": 0}).sort("receipt_date", -1).skip(skip).limit(limit).to_list(limit)
    
    for receipt in receipts:
        site = await db.sites.find_one({"id": receipt["site_id"]}, {"_id": 0})
        receipt["site_name"] = site["name"] if site else None
    
    return {
        "receipts": receipts,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit
    }

@api_router.post("/govt-receipts")
async def create_govt_receipt(request: GovtReceiptRequest, user: dict = Depends(require_permission("receipt_create"))):
    """Create govt receipt"""
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    
    receipt_no = await get_next_number(user["company_id"], "receipt", "REC")
    
    receipt = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "receipt_no": receipt_no,
        "receipt_date": request.receipt_date,
        "site_id": request.site_id,
        "project_id": site["project_id"],
        "ra_bill_no": request.ra_bill_no,
        "gross_amount": request.gross_amount,
        "tds_deduction": request.tds_deduction,
        "gst_deduction": request.gst_deduction,
        "retention_deduction": request.retention_deduction,
        "other_deduction": request.other_deduction,
        "net_amount": request.net_amount,
        "payment_mode": request.payment_mode,
        "cheque_no": request.cheque_no,
        "bank_account_id": request.bank_account_id,
        "remarks": request.remarks,
        "attachments": [],
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.govt_receipts.insert_one(receipt)
    await create_audit_log(user["company_id"], "govt_receipt", receipt["id"], "create", user["id"], user["name"], after_data=receipt)
    
    return {"message": "Receipt created", "receipt": serialize_doc(receipt)}

# ==================== Checking/Verification Routes ====================

@api_router.get("/checking/pending")
async def get_pending_entries(
    module: Optional[str] = None,
    user: dict = Depends(require_permission("checking_view"))
):
    """Get all unchecked entries across modules"""
    company_id = user["company_id"]
    entries = []
    
    modules_to_check = ["challans", "bills", "payments", "expenses", "govt_receipts", "stock_transactions"]
    if module:
        modules_to_check = [module]
    
    for mod in modules_to_check:
        collection = db[mod]
        docs = await collection.find({
            "company_id": company_id,
            "checked_status": "unchecked"
        }, {"_id": 0}).to_list(100)
        
        for doc in docs:
            # Add module type and related info
            doc["_module"] = mod
            
            # Add site name
            if doc.get("site_id"):
                site = await db.sites.find_one({"id": doc["site_id"]}, {"_id": 0})
                doc["site_name"] = site["name"] if site else None
            
            # Add party name
            if doc.get("party_id"):
                party = await db.parties.find_one({"id": doc["party_id"]}, {"_id": 0})
                doc["party_name"] = party["name"] if party else None
            
            entries.append(doc)
    
    # Sort by created_at
    entries.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    
    return {"entries": entries, "total": len(entries)}

@api_router.post("/checking/{module}/{entry_id}/verify")
async def verify_entry(
    module: str,
    entry_id: str,
    request: CheckRequest,
    user: dict = Depends(require_permission("checking_verify"))
):
    """Mark entry as checked or rejected"""
    module_map = {
        "challans": db.challans,
        "bills": db.bills,
        "payments": db.payments,
        "expenses": db.expenses,
        "govt_receipts": db.govt_receipts,
        "loans": db.loans,
        "interest_entries": db.interest_entries,
        "staff_advances": db.staff_advances,
        "stock_transactions": db.stock_transactions,
        "stock_transfers": db.stock_transfers
    }
    
    collection = module_map.get(module)
    if collection is None:
        raise HTTPException(status_code=400, detail="Invalid module")
    
    entry = await collection.find_one({"id": entry_id, "company_id": user["company_id"]}, {"_id": 0})
    if not entry:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    await collection.update_one(
        {"id": entry_id},
        {"$set": {
            "checked_status": request.checked_status,
            "checked_by": user["id"],
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "checker_comment": request.comment
        }}
    )
    
    return {"message": f"Entry marked as {request.checked_status}"}

# ==================== Loan Routes ====================

@api_router.get("/loans")
async def get_loans(
    status: Optional[str] = None,
    user: dict = Depends(require_permission("loan_view"))
):
    """Get all loans"""
    query = {"company_id": user["company_id"]}
    if status:
        query["status"] = status
    
    loans = await db.loans.find(query, {"_id": 0}).to_list(100)
    
    for loan in loans:
        party = await db.parties.find_one({"id": loan["lender_party_id"]}, {"_id": 0})
        loan["lender_name"] = party["name"] if party else None
    
    return {"loans": loans}

@api_router.post("/loans")
async def create_loan(request: LoanRequest, user: dict = Depends(require_permission("loan_manage"))):
    """Create new loan"""
    if not request.lender_party_id:
        raise HTTPException(status_code=400, detail="Lender party is required")
    loan_no = await get_next_number(user["company_id"], "loan", "LOAN")
    
    loan = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "loan_no": loan_no,
        "lender_party_id": request.lender_party_id,
        "principal_amount": request.principal_amount,
        "interest_rate": request.interest_rate,
        "start_date": request.start_date,
        "end_date": request.end_date,
        "repayment_terms": request.repayment_terms,
        "bank_account_id": request.bank_account_id,
        "status": "active",
        "remarks": request.remarks,
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.loans.insert_one(loan)
    
    return {"message": "Loan created", "loan": serialize_doc(loan)}

@api_router.get("/loans/{loan_id}/interest-entries")
async def get_interest_entries(loan_id: str, user: dict = Depends(get_current_user)):
    """Get interest entries for a loan"""
    loan = await db.loans.find_one({"id": loan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    entries = await db.interest_entries.find({"loan_id": loan_id, "company_id": user["company_id"]}, {"_id": 0}).sort("created_at", -1).to_list(500)
    total_due = sum(e.get("interest_due", 0) for e in entries)
    total_paid = sum(e.get("interest_paid", 0) for e in entries)
    balance = total_due - total_paid
    return {"entries": entries, "summary": {"total_due": total_due, "total_paid": total_paid, "balance": balance, "status": "advance" if balance < 0 else ("paid" if balance == 0 else "due")}}

class InterestEntryRequest(BaseModel):
    period_label: str
    interest_due: float
    interest_paid: float
    remarks: Optional[str] = None

@api_router.post("/loans/{loan_id}/interest-entries")
async def create_interest_entry(loan_id: str, request: InterestEntryRequest, user: dict = Depends(require_permission("loan_manage"))):
    """Create interest entry for a loan"""
    loan = await db.loans.find_one({"id": loan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    entry_no = await get_next_number(user["company_id"], "interest", "INT")
    balance = request.interest_due - request.interest_paid
    entry = {
        "id": str(uuid.uuid4()), "company_id": user["company_id"], "loan_id": loan_id,
        "entry_no": entry_no, "period_label": request.period_label,
        "interest_due": request.interest_due, "interest_paid": request.interest_paid,
        "balance": balance, "status": "advance" if balance < 0 else ("paid" if balance == 0 else "due"),
        "remarks": request.remarks, "checked_status": "unchecked",
        "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.interest_entries.insert_one(entry)
    await create_audit_log(user["company_id"], "interest_entry", entry["id"], "create", user["id"], user["name"], after_data=entry)
    return {"message": "Interest entry created", "entry": serialize_doc(entry)}

# ==================== Staff Advance Routes ====================

@api_router.get("/staff-advances")
async def get_staff_advances(
    staff_party_id: Optional[str] = None,
    status: Optional[str] = None,
    user: dict = Depends(require_permission("advance_view"))
):
    """Get staff advances"""
    query = {"company_id": user["company_id"]}
    if staff_party_id:
        query["staff_party_id"] = staff_party_id
    if status:
        query["status"] = status
    
    advances = await db.staff_advances.find(query, {"_id": 0}).to_list(500)
    
    for advance in advances:
        party = await db.parties.find_one({"id": advance["staff_party_id"]}, {"_id": 0})
        advance["staff_name"] = party["name"] if party else None
    
    return {"advances": advances}

@api_router.post("/staff-advances")
async def create_staff_advance(request: StaffAdvanceRequest, user: dict = Depends(require_permission("advance_create"))):
    """Create staff advance"""
    advance_no = await get_next_number(user["company_id"], "advance", "ADV")
    
    advance = {
        "id": str(uuid.uuid4()),
        "company_id": user["company_id"],
        "advance_no": advance_no,
        "advance_date": request.advance_date,
        "staff_party_id": request.staff_party_id,
        "amount": request.amount,
        "bank_account_id": request.bank_account_id,
        "is_cash": request.is_cash,
        "purpose": request.purpose,
        "status": "outstanding",
        "settled_amount": 0,
        "remarks": request.remarks,
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.staff_advances.insert_one(advance)
    
    return {"message": "Advance created", "advance": serialize_doc(advance)}

class SettlementRequest(BaseModel):
    settlement_date: str
    amount: float
    remarks: Optional[str] = None

@api_router.post("/staff-advances/{advance_id}/settle")
async def settle_advance(advance_id: str, request: SettlementRequest, user: dict = Depends(require_permission("advance_create"))):
    """Settle a staff advance"""
    advance = await db.staff_advances.find_one({"id": advance_id, "company_id": user["company_id"]}, {"_id": 0})
    if not advance:
        raise HTTPException(status_code=404, detail="Advance not found")
    if advance["status"] == "settled":
        raise HTTPException(status_code=400, detail="Advance already fully settled")
    if request.amount <= 0:
        raise HTTPException(status_code=400, detail="Settlement amount must be positive")

    new_settled = advance.get("settled_amount", 0) + request.amount
    remaining = advance["amount"] - new_settled
    new_status = "settled" if remaining <= 0 else "partially_settled"

    settlement = {
        "date": request.settlement_date, "amount": request.amount,
        "remarks": request.remarks, "settled_by": user["id"],
        "settled_at": datetime.now(timezone.utc).isoformat()
    }
    existing_settlements = advance.get("settlements", [])
    existing_settlements.append(settlement)

    await db.staff_advances.update_one({"id": advance_id}, {"$set": {
        "settled_amount": new_settled, "status": new_status,
        "settlements": existing_settlements,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }})
    await create_audit_log(user["company_id"], "staff_advance", advance_id, "settle", user["id"], user["name"],
                          before_data={"settled_amount": advance.get("settled_amount", 0), "status": advance["status"]},
                          after_data={"settled_amount": new_settled, "status": new_status})
    return {"message": f"Advance {new_status}", "settled_amount": new_settled, "remaining": max(0, remaining), "status": new_status}

# ==================== Audit Log Routes ====================

@api_router.get("/audit-logs")
async def get_audit_logs(
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    user_id: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    page: int = 1,
    limit: int = 50,
    user: dict = Depends(require_permission("audit_view"))
):
    """Get audit logs"""
    query = {"company_id": user["company_id"]}
    
    if entity_type:
        query["entity_type"] = entity_type
    if entity_id:
        query["entity_id"] = entity_id
    if user_id:
        query["user_id"] = user_id
    if from_date:
        query["created_at"] = {"$gte": from_date}
    if to_date:
        query.setdefault("created_at", {})["$lte"] = to_date
    
    skip = (page - 1) * limit
    total = await db.audit_logs.count_documents(query)
    logs = await db.audit_logs.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Sanitize ObjectIds and add user names
    import json
    for log in logs:
        # Remove any nested ObjectIds by converting to JSON-safe format
        for field in ["before_data", "after_data", "changes"]:
            if log.get(field):
                try:
                    log[field] = json.loads(json.dumps(log[field], default=str))
                except Exception:
                    log[field] = None
        if log.get("user_id"):
            u = await db.users.find_one({"id": log["user_id"]}, {"_id": 0, "name": 1, "phone": 1})
            log["user_phone"] = u["phone"] if u else None
    
    return {
        "logs": logs,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit
    }

# ==================== Dashboard Routes ====================

@api_router.get("/dashboard/stats")
async def get_dashboard_stats(user: dict = Depends(get_current_user)):
    """Get dashboard statistics"""
    company_id = user["company_id"]
    
    # Get counts
    total_challans = await db.challans.count_documents({"company_id": company_id})
    pending_challans = await db.challans.count_documents({"company_id": company_id, "status": {"$nin": ["converted", "rejected"]}})
    total_bills = await db.bills.count_documents({"company_id": company_id})
    total_payments = await db.payments.count_documents({"company_id": company_id})
    total_expenses = await db.expenses.count_documents({"company_id": company_id})
    
    # Unchecked counts
    unchecked_challans = await db.challans.count_documents({"company_id": company_id, "checked_status": "unchecked"})
    unchecked_bills = await db.bills.count_documents({"company_id": company_id, "checked_status": "unchecked"})
    unchecked_payments = await db.payments.count_documents({"company_id": company_id, "checked_status": "unchecked"})
    unchecked_expenses = await db.expenses.count_documents({"company_id": company_id, "checked_status": "unchecked"})
    
    # Pending user approvals
    pending_users = await db.users.count_documents({"company_id": company_id, "status": "pending"})
    
    # Calculate totals
    bills_pipeline = [
        {"$match": {"company_id": company_id}},
        {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}
    ]
    bills_total = await db.bills.aggregate(bills_pipeline).to_list(1)
    
    payments_pipeline = [
        {"$match": {"company_id": company_id}},
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ]
    payments_total = await db.payments.aggregate(payments_pipeline).to_list(1)
    
    receipts_pipeline = [
        {"$match": {"company_id": company_id}},
        {"$group": {"_id": None, "total": {"$sum": "$net_amount"}}}
    ]
    receipts_total = await db.govt_receipts.aggregate(receipts_pipeline).to_list(1)
    
    return {
        "challans": {
            "total": total_challans,
            "pending": pending_challans,
            "unchecked": unchecked_challans
        },
        "bills": {
            "total": total_bills,
            "unchecked": unchecked_bills,
            "total_amount": bills_total[0]["total"] if bills_total else 0
        },
        "payments": {
            "total": total_payments,
            "unchecked": unchecked_payments,
            "total_amount": payments_total[0]["total"] if payments_total else 0
        },
        "expenses": {
            "total": total_expenses,
            "unchecked": unchecked_expenses
        },
        "receipts": {
            "total_amount": receipts_total[0]["total"] if receipts_total else 0
        },
        "pending_users": pending_users,
        "total_unchecked": unchecked_challans + unchecked_bills + unchecked_payments + unchecked_expenses
    }

@api_router.get("/dashboard/recent-activity")
async def get_recent_activity(
    limit: int = 10,
    user: dict = Depends(get_current_user)
):
    """Get recent activity"""
    company_id = user["company_id"]
    activities = []
    
    # Get recent challans
    challans = await db.challans.find(
        {"company_id": company_id},
        {"_id": 0, "id": 1, "challan_no": 1, "created_at": 1, "status": 1}
    ).sort("created_at", -1).limit(5).to_list(5)
    
    for c in challans:
        activities.append({
            "type": "challan",
            "id": c["id"],
            "title": f"Challan {c['challan_no']}",
            "status": c["status"],
            "created_at": c["created_at"]
        })
    
    # Get recent bills
    bills = await db.bills.find(
        {"company_id": company_id},
        {"_id": 0, "id": 1, "bill_no": 1, "created_at": 1, "total_amount": 1}
    ).sort("created_at", -1).limit(5).to_list(5)
    
    for b in bills:
        activities.append({
            "type": "bill",
            "id": b["id"],
            "title": f"Bill {b['bill_no']}",
            "amount": b["total_amount"],
            "created_at": b["created_at"]
        })
    
    # Get recent payments
    payments = await db.payments.find(
        {"company_id": company_id},
        {"_id": 0, "id": 1, "payment_no": 1, "created_at": 1, "amount": 1}
    ).sort("created_at", -1).limit(5).to_list(5)
    
    for p in payments:
        activities.append({
            "type": "payment",
            "id": p["id"],
            "title": f"Payment {p['payment_no']}",
            "amount": p["amount"],
            "created_at": p["created_at"]
        })
    
    # Sort by created_at and limit
    activities.sort(key=lambda x: x["created_at"], reverse=True)
    
    return {"activities": activities[:limit]}

@api_router.get("/dashboard/analytics")
async def get_dashboard_analytics(user: dict = Depends(get_current_user)):
    """Get dashboard analytics data for charts"""
    company_id = user["company_id"]

    # 1. Site-wise spending (bills + expenses)
    sites_list = await db.sites.find({"company_id": company_id}, {"_id": 0}).to_list(100)
    site_spending = []
    for site in sites_list:
        bills_total = await db.bills.aggregate([
            {"$match": {"company_id": company_id, "site_id": site["id"]}},
            {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}
        ]).to_list(1)
        expenses_total = await db.expenses.aggregate([
            {"$match": {"company_id": company_id, "site_id": site["id"]}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        payments_total = await db.payments.aggregate([
            {"$match": {"company_id": company_id, "site_id": site["id"]}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        b = bills_total[0]["total"] if bills_total else 0
        e = expenses_total[0]["total"] if expenses_total else 0
        p = payments_total[0]["total"] if payments_total else 0
        if b > 0 or e > 0 or p > 0:
            site_spending.append({
                "name": site["name"][:15],
                "bills": b, "expenses": e, "payments": p
            })
    site_spending.sort(key=lambda x: x["bills"] + x["expenses"], reverse=True)

    # 2. Monthly bill vs payment comparison (last 6 months)
    monthly_data = []
    now = datetime.now(timezone.utc)
    for i in range(5, -1, -1):
        month_start = (now.replace(day=1) - timedelta(days=30 * i)).replace(day=1)
        if month_start.month == 12:
            month_end = month_start.replace(year=month_start.year + 1, month=1, day=1)
        else:
            month_end = month_start.replace(month=month_start.month + 1, day=1)
        ms = month_start.strftime("%Y-%m-%d")
        me = month_end.strftime("%Y-%m-%d")
        label = month_start.strftime("%b %y")

        bills_agg = await db.bills.aggregate([
            {"$match": {"company_id": company_id, "bill_date": {"$gte": ms, "$lt": me}}},
            {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}
        ]).to_list(1)
        payments_agg = await db.payments.aggregate([
            {"$match": {"company_id": company_id, "payment_date": {"$gte": ms, "$lt": me}}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        receipts_agg = await db.govt_receipts.aggregate([
            {"$match": {"company_id": company_id, "receipt_date": {"$gte": ms, "$lt": me}}},
            {"$group": {"_id": None, "total": {"$sum": "$net_amount"}}}
        ]).to_list(1)
        monthly_data.append({
            "month": label,
            "bills": bills_agg[0]["total"] if bills_agg else 0,
            "payments": payments_agg[0]["total"] if payments_agg else 0,
            "receipts": receipts_agg[0]["total"] if receipts_agg else 0,
        })

    # 3. Expense category breakdown
    expense_cats = await db.expenses.aggregate([
        {"$match": {"company_id": company_id}},
        {"$group": {"_id": "$category", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}
    ]).to_list(50)
    category_data = [{"name": c["_id"] or "Other", "value": c["total"], "count": c["count"]} for c in expense_cats if c["total"] > 0]
    category_data.sort(key=lambda x: x["value"], reverse=True)

    # 4. Party type distribution (bills)
    party_dist = await db.bills.aggregate([
        {"$match": {"company_id": company_id}},
        {"$group": {"_id": "$party_type", "total": {"$sum": "$total_amount"}, "count": {"$sum": 1}}}
    ]).to_list(10)
    party_data = [{"name": (p["_id"] or "other").replace("_", " ").title(), "value": p["total"], "count": p["count"]} for p in party_dist]

    return {
        "site_spending": site_spending,
        "monthly_trend": monthly_data,
        "expense_categories": category_data,
        "party_distribution": party_data,
    }

# ==================== Report Export ====================

@api_router.get("/reports/export/excel")
async def export_report_excel(
    report_type: str = Query(...),
    site_id: Optional[str] = None,
    party_type: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Export report to Excel"""
    import xlsxwriter
    import io
    from starlette.responses import StreamingResponse

    output = io.BytesIO()
    workbook = xlsxwriter.Workbook(output, {'in_memory': True})
    worksheet = workbook.add_worksheet(report_type.replace('-', ' ').title())

    header_fmt = workbook.add_format({'bold': True, 'bg_color': '#0EA5E9', 'font_color': 'white', 'border': 1})
    money_fmt = workbook.add_format({'num_format': '#,##0', 'border': 1})
    cell_fmt = workbook.add_format({'border': 1})

    company_id = user["company_id"]
    query = {"company_id": company_id}
    if site_id:
        query["site_id"] = site_id

    if report_type == "bill-register":
        if party_type:
            query["party_type"] = party_type
        if from_date:
            query["bill_date"] = {"$gte": from_date}
        if to_date:
            query.setdefault("bill_date", {})["$lte"] = to_date
        bills = await db.bills.find(query, {"_id": 0}).sort("bill_date", -1).to_list(5000)
        headers = ["Bill No", "Date", "Type", "Site", "Party", "Amount", "Status"]
        for i, h in enumerate(headers):
            worksheet.write(0, i, h, header_fmt)
        for r, b in enumerate(bills, 1):
            site = await db.sites.find_one({"id": b.get("site_id")}, {"_id": 0})
            party = await db.parties.find_one({"id": b.get("party_id")}, {"_id": 0})
            worksheet.write(r, 0, b.get("bill_no", ""), cell_fmt)
            worksheet.write(r, 1, b.get("bill_date", ""), cell_fmt)
            worksheet.write(r, 2, (b.get("bill_type", "")).replace("_", " ").title(), cell_fmt)
            worksheet.write(r, 3, site["name"] if site else "", cell_fmt)
            worksheet.write(r, 4, party["name"] if party else "", cell_fmt)
            worksheet.write(r, 5, b.get("total_amount", 0), money_fmt)
            worksheet.write(r, 6, b.get("checked_status", ""), cell_fmt)
        worksheet.set_column(0, 6, 18)

    elif report_type == "payment-register":
        if party_type:
            query["party_type"] = party_type
        if from_date:
            query["payment_date"] = {"$gte": from_date}
        if to_date:
            query.setdefault("payment_date", {})["$lte"] = to_date
        payments = await db.payments.find(query, {"_id": 0}).sort("payment_date", -1).to_list(5000)
        headers = ["Payment No", "Date", "Type", "Site", "Party", "Mode", "Amount", "Status"]
        for i, h in enumerate(headers):
            worksheet.write(0, i, h, header_fmt)
        for r, p in enumerate(payments, 1):
            site = await db.sites.find_one({"id": p.get("site_id")}, {"_id": 0})
            party = await db.parties.find_one({"id": p.get("party_id")}, {"_id": 0})
            worksheet.write(r, 0, p.get("payment_no", ""), cell_fmt)
            worksheet.write(r, 1, p.get("payment_date", ""), cell_fmt)
            worksheet.write(r, 2, (p.get("payment_type", "")).replace("_", " ").title(), cell_fmt)
            worksheet.write(r, 3, site["name"] if site else "", cell_fmt)
            worksheet.write(r, 4, party["name"] if party else "", cell_fmt)
            worksheet.write(r, 5, "Cash" if p.get("is_cash") else "Bank", cell_fmt)
            worksheet.write(r, 6, p.get("amount", 0), money_fmt)
            worksheet.write(r, 7, p.get("checked_status", ""), cell_fmt)
        worksheet.set_column(0, 7, 18)

    elif report_type == "dues-summary":
        party_q = {"company_id": company_id, "status": "active"}
        if party_type:
            party_q["party_type"] = party_type
        parties = await db.parties.find(party_q, {"_id": 0}).to_list(1000)
        headers = ["Party", "Type", "Billed", "Paid", "Outstanding"]
        for i, h in enumerate(headers):
            worksheet.write(0, i, h, header_fmt)
        row = 1
        for p in parties:
            bq = {"company_id": company_id, "party_id": p["id"]}
            pq = {"company_id": company_id, "party_id": p["id"]}
            if site_id:
                bq["site_id"] = site_id
                pq["site_id"] = site_id
            b_list = await db.bills.find(bq, {"_id": 0, "total_amount": 1}).to_list(1000)
            p_list = await db.payments.find(pq, {"_id": 0, "amount": 1}).to_list(1000)
            billed = sum(x.get("total_amount", 0) for x in b_list)
            paid = sum(x.get("amount", 0) for x in p_list)
            opening = p.get("opening_balance", 0)
            if p.get("opening_balance_type") == "dr":
                opening = -opening
            outstanding = opening + billed - paid
            if billed > 0 or paid > 0 or abs(outstanding) > 0:
                worksheet.write(row, 0, p["name"], cell_fmt)
                worksheet.write(row, 1, p.get("party_type", "").replace("_", " ").title(), cell_fmt)
                worksheet.write(row, 2, billed, money_fmt)
                worksheet.write(row, 3, paid, money_fmt)
                worksheet.write(row, 4, outstanding, money_fmt)
                row += 1
        worksheet.set_column(0, 4, 20)

    else:
        worksheet.write(0, 0, "Report type not supported for export", cell_fmt)

    workbook.close()
    output.seek(0)
    filename = f"{report_type}_{datetime.now(timezone.utc).strftime('%Y%m%d')}.xlsx"
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@api_router.get("/reports/export/pdf")
async def export_report_pdf(
    report_type: str = Query(...),
    site_id: Optional[str] = None,
    party_type: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Export report to PDF"""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    import io
    from starlette.responses import StreamingResponse

    output = io.BytesIO()
    doc = SimpleDocTemplate(output, pagesize=landscape(A4), leftMargin=15*mm, rightMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)
    styles = getSampleStyleSheet()
    elements = []

    company = await db.companies.find_one({"id": user["company_id"]}, {"_id": 0})
    company_name = company["name"] if company else "Company"
    elements.append(Paragraph(f"<b>{company_name}</b>", styles['Title']))
    elements.append(Paragraph(f"{report_type.replace('-', ' ').title()} Report", styles['Heading2']))
    elements.append(Spacer(1, 10))

    company_id = user["company_id"]

    if report_type == "bill-register":
        query = {"company_id": company_id}
        if site_id: query["site_id"] = site_id
        if party_type: query["party_type"] = party_type
        if from_date: query["bill_date"] = {"$gte": from_date}
        if to_date: query.setdefault("bill_date", {})["$lte"] = to_date
        bills = await db.bills.find(query, {"_id": 0}).sort("bill_date", -1).to_list(5000)
        data = [["Bill No", "Date", "Type", "Site", "Party", "Amount", "Status"]]
        for b in bills:
            site = await db.sites.find_one({"id": b.get("site_id")}, {"_id": 0})
            party = await db.parties.find_one({"id": b.get("party_id")}, {"_id": 0})
            data.append([b.get("bill_no",""), b.get("bill_date",""), b.get("bill_type","").replace("_"," ").title(),
                         site["name"] if site else "", party["name"] if party else "",
                         f"Rs {b.get('total_amount',0):,.0f}", b.get("checked_status","")])
        total = sum(b.get("total_amount",0) for b in bills)
        data.append(["", "", "", "", "TOTAL", f"Rs {total:,.0f}", ""])

    elif report_type == "payment-register":
        query = {"company_id": company_id}
        if site_id: query["site_id"] = site_id
        if from_date: query["payment_date"] = {"$gte": from_date}
        if to_date: query.setdefault("payment_date", {})["$lte"] = to_date
        payments = await db.payments.find(query, {"_id": 0}).sort("payment_date", -1).to_list(5000)
        data = [["Payment No", "Date", "Type", "Site", "Party", "Mode", "Amount"]]
        for p in payments:
            site = await db.sites.find_one({"id": p.get("site_id")}, {"_id": 0})
            party = await db.parties.find_one({"id": p.get("party_id")}, {"_id": 0})
            data.append([p.get("payment_no",""), p.get("payment_date",""), p.get("payment_type","").replace("_"," ").title(),
                         site["name"] if site else "", party["name"] if party else "",
                         "Cash" if p.get("is_cash") else "Bank", f"Rs {p.get('amount',0):,.0f}"])
        total = sum(p.get("amount",0) for p in payments)
        data.append(["", "", "", "", "", "TOTAL", f"Rs {total:,.0f}"])

    elif report_type == "dues-summary":
        party_q = {"company_id": company_id, "status": "active"}
        if party_type: party_q["party_type"] = party_type
        parties = await db.parties.find(party_q, {"_id": 0}).to_list(1000)
        data = [["Party", "Type", "Billed", "Paid", "Outstanding"]]
        for p in parties:
            bq = {"company_id": company_id, "party_id": p["id"]}
            pq = {"company_id": company_id, "party_id": p["id"]}
            b_list = await db.bills.find(bq, {"_id": 0, "total_amount": 1}).to_list(1000)
            p_list = await db.payments.find(pq, {"_id": 0, "amount": 1}).to_list(1000)
            billed = sum(x.get("total_amount", 0) for x in b_list)
            paid = sum(x.get("amount", 0) for x in p_list)
            opening = p.get("opening_balance", 0)
            if p.get("opening_balance_type") == "dr": opening = -opening
            outstanding = opening + billed - paid
            if billed > 0 or paid > 0 or abs(outstanding) > 0:
                data.append([p["name"], p.get("party_type","").replace("_"," ").title(),
                             f"Rs {billed:,.0f}", f"Rs {paid:,.0f}", f"Rs {outstanding:,.0f}"])
    else:
        data = [["Report type not supported for PDF export"]]

    if len(data) > 1:
        t = Table(data, repeatRows=1)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0EA5E9')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.HexColor('#F8FAFC')]),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#F1F5F9')),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(t)

    doc.build(elements)
    output.seek(0)
    filename = f"{report_type}_{datetime.now(timezone.utc).strftime('%Y%m%d')}.pdf"
    return StreamingResponse(output, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={filename}"})

# ==================== INVENTORY MANAGEMENT ====================

class GRNRequest(BaseModel):
    grn_date: str
    site_id: str
    party_id: Optional[str] = None
    source_challan_id: Optional[str] = None
    items: List[dict]  # [{item_id, item_name, unit, quantity, rate, amount}]
    vehicle_no: Optional[str] = None
    remarks: Optional[str] = None

class ConsumptionRequest(BaseModel):
    consumption_date: str
    site_id: str
    items: List[dict]  # [{item_id, item_name, unit, quantity, purpose}]
    issued_to: Optional[str] = None
    work_description: Optional[str] = None
    remarks: Optional[str] = None

class TransferRequest(BaseModel):
    transfer_date: str
    from_site_id: str
    to_site_id: str
    items: List[dict]  # [{item_id, item_name, unit, quantity}]
    remarks: Optional[str] = None

class AdjustmentRequest(BaseModel):
    adjustment_date: str
    site_id: str
    adjustment_type: str  # "increase" or "decrease"
    items: List[dict]  # [{item_id, item_name, unit, quantity, reason}]
    remarks: Optional[str] = None

async def update_stock(company_id: str, site_id: str, item_id: str, item_name: str, unit: str, qty_change: float, rate: float = 0):
    """Update inventory_stock materialized view"""
    existing = await db.inventory_stock.find_one({"company_id": company_id, "site_id": site_id, "item_id": item_id}, {"_id": 0})
    if existing:
        new_qty = existing.get("quantity", 0) + qty_change
        # Weighted average rate for inbound
        if qty_change > 0 and rate > 0:
            old_val = existing.get("quantity", 0) * existing.get("avg_rate", 0)
            new_val = qty_change * rate
            total_qty = existing.get("quantity", 0) + qty_change
            avg_rate = (old_val + new_val) / total_qty if total_qty > 0 else rate
        else:
            avg_rate = existing.get("avg_rate", 0)
        await db.inventory_stock.update_one(
            {"company_id": company_id, "site_id": site_id, "item_id": item_id},
            {"$set": {"quantity": new_qty, "avg_rate": avg_rate, "value": new_qty * avg_rate, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
    else:
        await db.inventory_stock.insert_one({
            "id": str(uuid.uuid4()), "company_id": company_id, "site_id": site_id,
            "item_id": item_id, "item_name": item_name, "unit": unit,
            "quantity": max(0, qty_change), "avg_rate": rate, "value": max(0, qty_change) * rate,
            "min_stock": 0, "reorder_level": 0,
            "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
        })

# --- Inventory Dashboard ---
@api_router.get("/inventory/dashboard")
async def inventory_dashboard(site_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Inventory dashboard summary"""
    query = {"company_id": user["company_id"]}
    if site_id:
        query["site_id"] = site_id
    stocks = await db.inventory_stock.find(query, {"_id": 0}).to_list(5000)
    
    # Per-site summary
    site_summary = {}
    for s in stocks:
        sid = s["site_id"]
        if sid not in site_summary:
            site_obj = await db.sites.find_one({"id": sid}, {"_id": 0})
            site_summary[sid] = {"site_id": sid, "site_name": site_obj["name"] if site_obj else "?", "item_count": 0, "total_value": 0, "low_stock_count": 0}
        site_summary[sid]["item_count"] += 1
        site_summary[sid]["total_value"] += s.get("value", 0)
        if s.get("quantity", 0) <= s.get("reorder_level", 0) and s.get("reorder_level", 0) > 0:
            site_summary[sid]["low_stock_count"] += 1

    total_items = len(set(s["item_id"] for s in stocks))
    total_value = sum(s.get("value", 0) for s in stocks)
    total_qty = sum(s.get("quantity", 0) for s in stocks)
    
    # Recent transactions
    recent_txns = await db.stock_transactions.find({"company_id": user["company_id"]}, {"_id": 0}).sort("created_at", -1).limit(10).to_list(10)
    for t in recent_txns:
        site_obj = await db.sites.find_one({"id": t.get("site_id")}, {"_id": 0})
        t["site_name"] = site_obj["name"] if site_obj else None

    return {"sites": list(site_summary.values()), "total_items": total_items, "total_value": total_value, "total_qty": total_qty, "recent_transactions": recent_txns}

# --- Current Stock ---
@api_router.get("/inventory/stock")
async def get_inventory_stock(
    site_id: Optional[str] = None, item_id: Optional[str] = None,
    category: Optional[str] = None, low_stock_only: bool = False,
    user: dict = Depends(get_current_user)
):
    """Get current stock levels"""
    query = {"company_id": user["company_id"]}
    if site_id: query["site_id"] = site_id
    if item_id: query["item_id"] = item_id
    
    stocks = await db.inventory_stock.find(query, {"_id": 0}).to_list(5000)
    
    for s in stocks:
        site = await db.sites.find_one({"id": s["site_id"]}, {"_id": 0})
        s["site_name"] = site["name"] if site else None
        if category:
            item = await db.items.find_one({"id": s["item_id"]}, {"_id": 0})
            if item and item.get("category") != category:
                continue
    
    if low_stock_only:
        stocks = [s for s in stocks if s.get("quantity", 0) <= s.get("reorder_level", 0) and s.get("reorder_level", 0) > 0]
    
    return {"stocks": stocks, "total": len(stocks)}

# --- Stock Ledger (Item movement history) ---
@api_router.get("/inventory/stock-ledger/{item_id}")
async def get_stock_ledger(
    item_id: str, site_id: Optional[str] = None,
    from_date: Optional[str] = None, to_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Item-wise stock movement ledger"""
    query = {"company_id": user["company_id"], "items.item_id": item_id}
    if site_id: query["site_id"] = site_id
    if from_date: query["txn_date"] = {"$gte": from_date}
    if to_date: query.setdefault("txn_date", {})["$lte"] = to_date
    
    txns = await db.stock_transactions.find(query, {"_id": 0}).sort("txn_date", 1).to_list(5000)
    
    item = await db.items.find_one({"id": item_id}, {"_id": 0})
    entries = []
    running_qty = 0
    for t in txns:
        site = await db.sites.find_one({"id": t.get("site_id")}, {"_id": 0})
        for line in t.get("items", []):
            if line.get("item_id") == item_id:
                inbound = line.get("quantity", 0) if t["txn_type"] in ("grn_receive", "transfer_in", "adjustment_plus", "opening_stock", "return_in") else 0
                outbound = line.get("quantity", 0) if t["txn_type"] in ("consumption", "transfer_out", "adjustment_minus", "return_out") else 0
                running_qty += inbound - outbound
                entries.append({
                    "date": t["txn_date"], "txn_type": t["txn_type"], "txn_no": t.get("txn_no", ""),
                    "site_name": site["name"] if site else None,
                    "description": t.get("remarks", ""),
                    "inbound": inbound, "outbound": outbound, "balance": running_qty,
                    "rate": line.get("rate", 0), "checked_status": t.get("checked_status", "unchecked")
                })
    
    return {"item": {"id": item_id, "name": item["name"] if item else "?", "unit": item["unit"] if item else "nos"}, "entries": entries, "closing_qty": running_qty}

# --- GRN (Goods Received Note) ---
@api_router.post("/inventory/grn")
async def create_grn(request: GRNRequest, user: dict = Depends(require_permission("challan_create"))):
    """Create GRN - goods received at site"""
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    
    grn_no = await get_next_number(user["company_id"], "grn", "GRN")
    total = sum(i.get("amount", i.get("quantity", 0) * i.get("rate", 0)) for i in request.items)
    
    txn = {
        "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "txn_no": grn_no, "txn_type": "grn_receive", "txn_date": request.grn_date,
        "site_id": request.site_id, "project_id": site.get("project_id"),
        "party_id": request.party_id, "source_challan_id": request.source_challan_id,
        "items": request.items, "total_amount": total,
        "vehicle_no": request.vehicle_no, "remarks": request.remarks,
        "checked_status": "unchecked",
        "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.stock_transactions.insert_one(txn)
    
    # Update stock
    for item in request.items:
        await update_stock(user["company_id"], request.site_id, item.get("item_id", ""), item.get("item_name", ""), item.get("unit", "nos"), item.get("quantity", 0), item.get("rate", 0))
    
    await create_audit_log(user["company_id"], "inventory_grn", txn["id"], "create", user["id"], user["name"], after_data={"txn_no": grn_no, "items": len(request.items), "total": total})
    return {"message": "GRN created", "grn": serialize_doc(txn)}

# --- Consumption / Issue ---
@api_router.post("/inventory/consumption")
async def create_consumption(request: ConsumptionRequest, user: dict = Depends(require_permission("challan_create"))):
    """Record material consumption at site"""
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    
    issue_no = await get_next_number(user["company_id"], "consumption", "ISS")
    
    txn = {
        "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "txn_no": issue_no, "txn_type": "consumption", "txn_date": request.consumption_date,
        "site_id": request.site_id, "project_id": site.get("project_id"),
        "items": request.items, "issued_to": request.issued_to,
        "work_description": request.work_description, "remarks": request.remarks,
        "checked_status": "unchecked",
        "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.stock_transactions.insert_one(txn)
    
    for item in request.items:
        await update_stock(user["company_id"], request.site_id, item.get("item_id", ""), item.get("item_name", ""), item.get("unit", "nos"), -item.get("quantity", 0))
    
    await create_audit_log(user["company_id"], "inventory_consumption", txn["id"], "create", user["id"], user["name"], after_data={"txn_no": issue_no, "items": len(request.items)})
    return {"message": "Consumption recorded", "consumption": serialize_doc(txn)}

# --- Stock Transfer ---
@api_router.post("/inventory/transfer")
async def create_transfer(request: TransferRequest, user: dict = Depends(require_permission("challan_create"))):
    """Create stock transfer request between sites"""
    from_site = await db.sites.find_one({"id": request.from_site_id, "company_id": user["company_id"]}, {"_id": 0})
    to_site = await db.sites.find_one({"id": request.to_site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not from_site: raise HTTPException(status_code=404, detail="Source site not found")
    if not to_site: raise HTTPException(status_code=404, detail="Destination site not found")
    if request.from_site_id == request.to_site_id: raise HTTPException(status_code=400, detail="Cannot transfer to same site")
    
    transfer_no = await get_next_number(user["company_id"], "transfer", "TRF")
    
    transfer = {
        "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "transfer_no": transfer_no, "transfer_date": request.transfer_date,
        "from_site_id": request.from_site_id, "to_site_id": request.to_site_id,
        "from_site_name": from_site["name"], "to_site_name": to_site["name"],
        "items": request.items, "status": "pending",
        "remarks": request.remarks, "checked_status": "unchecked",
        "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.stock_transfers.insert_one(transfer)
    await create_audit_log(user["company_id"], "stock_transfer", transfer["id"], "create", user["id"], user["name"], after_data={"transfer_no": transfer_no})
    return {"message": "Transfer request created", "transfer": serialize_doc(transfer)}

@api_router.get("/inventory/transfers")
async def get_transfers(status: Optional[str] = None, user: dict = Depends(get_current_user)):
    query = {"company_id": user["company_id"]}
    if status: query["status"] = status
    transfers = await db.stock_transfers.find(query, {"_id": 0}).sort("created_at", -1).to_list(500)
    return {"transfers": transfers}

@api_router.post("/inventory/transfer/{transfer_id}/approve")
async def approve_transfer(transfer_id: str, user: dict = Depends(require_permission("challan_approve"))):
    """Approve transfer - deduct from source, add to destination"""
    transfer = await db.stock_transfers.find_one({"id": transfer_id, "company_id": user["company_id"]}, {"_id": 0})
    if not transfer: raise HTTPException(status_code=404, detail="Transfer not found")
    if transfer["status"] != "pending": raise HTTPException(status_code=400, detail="Transfer already processed")
    
    # Create outbound txn from source
    out_no = await get_next_number(user["company_id"], "transfer_out", "TRF-OUT")
    out_txn = {
        "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "txn_no": out_no, "txn_type": "transfer_out", "txn_date": transfer["transfer_date"],
        "site_id": transfer["from_site_id"], "transfer_id": transfer_id,
        "items": transfer["items"], "remarks": f"Transfer to {transfer['to_site_name']}",
        "checked_status": "unchecked", "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.stock_transactions.insert_one(out_txn)
    
    # Create inbound txn at destination
    in_no = await get_next_number(user["company_id"], "transfer_in", "TRF-IN")
    in_txn = {
        "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "txn_no": in_no, "txn_type": "transfer_in", "txn_date": transfer["transfer_date"],
        "site_id": transfer["to_site_id"], "transfer_id": transfer_id,
        "items": transfer["items"], "remarks": f"Transfer from {transfer['from_site_name']}",
        "checked_status": "unchecked", "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.stock_transactions.insert_one(in_txn)
    
    # Update stock
    for item in transfer["items"]:
        await update_stock(user["company_id"], transfer["from_site_id"], item.get("item_id", ""), item.get("item_name", ""), item.get("unit", "nos"), -item.get("quantity", 0))
        await update_stock(user["company_id"], transfer["to_site_id"], item.get("item_id", ""), item.get("item_name", ""), item.get("unit", "nos"), item.get("quantity", 0))
    
    await db.stock_transfers.update_one({"id": transfer_id}, {"$set": {"status": "completed", "approved_by": user["id"], "approved_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(user["company_id"], "stock_transfer", transfer_id, "approve", user["id"], user["name"])
    return {"message": "Transfer approved and completed"}

# --- Stock Adjustment ---
@api_router.post("/inventory/adjustment")
async def create_adjustment(request: AdjustmentRequest, user: dict = Depends(require_permission("bill_create"))):
    """Stock adjustment (increase/decrease)"""
    site = await db.sites.find_one({"id": request.site_id, "company_id": user["company_id"]}, {"_id": 0})
    if not site: raise HTTPException(status_code=404, detail="Site not found")
    
    adj_no = await get_next_number(user["company_id"], "adjustment", "ADJ")
    txn_type = "adjustment_plus" if request.adjustment_type == "increase" else "adjustment_minus"
    
    txn = {
        "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "txn_no": adj_no, "txn_type": txn_type, "txn_date": request.adjustment_date,
        "site_id": request.site_id, "project_id": site.get("project_id"),
        "items": request.items, "remarks": request.remarks,
        "checked_status": "unchecked",
        "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.stock_transactions.insert_one(txn)
    
    multiplier = 1 if request.adjustment_type == "increase" else -1
    for item in request.items:
        await update_stock(user["company_id"], request.site_id, item.get("item_id", ""), item.get("item_name", ""), item.get("unit", "nos"), multiplier * item.get("quantity", 0))
    
    await create_audit_log(user["company_id"], "stock_adjustment", txn["id"], "create", user["id"], user["name"], after_data={"txn_no": adj_no, "type": request.adjustment_type})
    return {"message": "Adjustment recorded", "adjustment": serialize_doc(txn)}

# --- All Stock Transactions ---
@api_router.get("/inventory/transactions")
async def get_stock_transactions(
    site_id: Optional[str] = None, txn_type: Optional[str] = None,
    checked_status: Optional[str] = None,
    from_date: Optional[str] = None, to_date: Optional[str] = None,
    page: int = 1, limit: int = 50,
    user: dict = Depends(get_current_user)
):
    query = {"company_id": user["company_id"]}
    if site_id: query["site_id"] = site_id
    if txn_type: query["txn_type"] = txn_type
    if checked_status: query["checked_status"] = checked_status
    if from_date: query["txn_date"] = {"$gte": from_date}
    if to_date: query.setdefault("txn_date", {})["$lte"] = to_date
    
    skip = (page - 1) * limit
    total = await db.stock_transactions.count_documents(query)
    txns = await db.stock_transactions.find(query, {"_id": 0}).sort("txn_date", -1).skip(skip).limit(limit).to_list(limit)
    
    for t in txns:
        site = await db.sites.find_one({"id": t.get("site_id")}, {"_id": 0})
        t["site_name"] = site["name"] if site else None
    
    return {"transactions": txns, "total": total, "page": page, "pages": (total + limit - 1) // limit}

# --- Inventory Reports ---
@api_router.get("/inventory/reports/valuation")
async def inventory_valuation(site_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Stock valuation report"""
    query = {"company_id": user["company_id"]}
    if site_id: query["site_id"] = site_id
    stocks = await db.inventory_stock.find(query, {"_id": 0}).to_list(5000)
    
    for s in stocks:
        site = await db.sites.find_one({"id": s["site_id"]}, {"_id": 0})
        s["site_name"] = site["name"] if site else None
    
    # Group by item
    by_item = {}
    for s in stocks:
        iid = s["item_id"]
        if iid not in by_item:
            by_item[iid] = {"item_id": iid, "item_name": s["item_name"], "unit": s["unit"], "total_qty": 0, "total_value": 0, "sites": []}
        by_item[iid]["total_qty"] += s.get("quantity", 0)
        by_item[iid]["total_value"] += s.get("value", 0)
        by_item[iid]["sites"].append({"site_name": s.get("site_name"), "quantity": s.get("quantity", 0), "value": s.get("value", 0), "avg_rate": s.get("avg_rate", 0)})
    
    data = sorted(by_item.values(), key=lambda x: x["total_value"], reverse=True)
    total_value = sum(d["total_value"] for d in data)
    return {"data": data, "total_value": total_value}

@api_router.get("/inventory/reports/movement")
async def inventory_movement(
    site_id: Optional[str] = None,
    from_date: Optional[str] = None, to_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Stock movement summary report"""
    query = {"company_id": user["company_id"]}
    if site_id: query["site_id"] = site_id
    if from_date: query["txn_date"] = {"$gte": from_date}
    if to_date: query.setdefault("txn_date", {})["$lte"] = to_date
    
    txns = await db.stock_transactions.find(query, {"_id": 0}).to_list(5000)
    
    inbound_types = {"grn_receive", "transfer_in", "adjustment_plus", "opening_stock", "return_in"}
    outbound_types = {"consumption", "transfer_out", "adjustment_minus", "return_out"}
    
    summary = {"total_inbound": 0, "total_outbound": 0, "by_type": {}}
    for t in txns:
        ttype = t["txn_type"]
        if ttype not in summary["by_type"]:
            summary["by_type"][ttype] = {"count": 0, "total_qty": 0}
        summary["by_type"][ttype]["count"] += 1
        for item in t.get("items", []):
            qty = item.get("quantity", 0)
            summary["by_type"][ttype]["total_qty"] += qty
            if ttype in inbound_types:
                summary["total_inbound"] += qty
            elif ttype in outbound_types:
                summary["total_outbound"] += qty
    
    return {"summary": summary}

# --- Set Reorder Levels ---
@api_router.put("/inventory/stock/{stock_id}/reorder")
async def set_reorder_level(stock_id: str, min_stock: float = 0, reorder_level: float = 0, user: dict = Depends(get_current_user)):
    await db.inventory_stock.update_one(
        {"id": stock_id, "company_id": user["company_id"]},
        {"$set": {"min_stock": min_stock, "reorder_level": reorder_level, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    return {"message": "Reorder level updated"}

# Also add stock_transactions to checking module


@api_router.get("/ledgers/{party_id}")
async def get_party_ledger(
    party_id: str,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Get party ledger with all transactions"""
    party = await db.parties.find_one({"id": party_id, "company_id": user["company_id"]}, {"_id": 0})
    if not party:
        raise HTTPException(status_code=404, detail="Party not found")

    entries = []
    bill_query = {"company_id": user["company_id"], "party_id": party_id}
    payment_query = {"company_id": user["company_id"], "party_id": party_id}

    if from_date:
        bill_query["bill_date"] = {"$gte": from_date}
        payment_query["payment_date"] = {"$gte": from_date}
    if to_date:
        bill_query.setdefault("bill_date", {})["$lte"] = to_date
        payment_query.setdefault("payment_date", {})["$lte"] = to_date

    bills = await db.bills.find(bill_query, {"_id": 0}).to_list(1000)
    for b in bills:
        site = await db.sites.find_one({"id": b.get("site_id")}, {"_id": 0})
        entries.append({
            "date": b.get("bill_date", b.get("created_at", "")),
            "type": "bill",
            "ref_no": b.get("bill_no", ""),
            "description": f"{b.get('bill_type', 'bill').replace('_', ' ').title()} - {site['name'] if site else 'N/A'}",
            "debit": b.get("total_amount", 0),
            "credit": 0,
            "site_name": site["name"] if site else None,
        })

    payments = await db.payments.find(payment_query, {"_id": 0}).to_list(1000)
    for p in payments:
        site = await db.sites.find_one({"id": p.get("site_id")}, {"_id": 0})
        entries.append({
            "date": p.get("payment_date", p.get("created_at", "")),
            "type": "payment",
            "ref_no": p.get("payment_no", ""),
            "description": f"Payment {'(Cash)' if p.get('is_cash') else '(Bank)'} - {site['name'] if site else 'N/A'}",
            "debit": 0,
            "credit": p.get("amount", 0),
            "site_name": site["name"] if site else None,
        })

    entries.sort(key=lambda x: x["date"])

    opening = party.get("opening_balance", 0)
    if party.get("opening_balance_type") == "dr":
        opening = -opening

    running = opening
    for e in entries:
        running = running + e["debit"] - e["credit"]
        e["balance"] = running

    total_debit = sum(e["debit"] for e in entries)
    total_credit = sum(e["credit"] for e in entries)

    return {
        "party": {
            "id": party["id"],
            "name": party["name"],
            "party_type": party["party_type"],
            "opening_balance": party.get("opening_balance", 0),
            "opening_balance_type": party.get("opening_balance_type", "cr"),
        },
        "entries": entries,
        "summary": {
            "opening_balance": opening,
            "total_debit": total_debit,
            "total_credit": total_credit,
            "closing_balance": running,
        }
    }

# ==================== Reports Routes ====================

@api_router.get("/reports/dues-summary")
async def report_dues_summary(
    site_id: Optional[str] = None,
    party_type: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Dues summary - outstanding amounts by party"""
    party_query = {"company_id": user["company_id"], "status": "active"}
    if party_type:
        party_query["party_type"] = party_type

    parties = await db.parties.find(party_query, {"_id": 0}).to_list(1000)
    results = []

    for p in parties:
        bill_q = {"company_id": user["company_id"], "party_id": p["id"]}
        pay_q = {"company_id": user["company_id"], "party_id": p["id"]}
        if site_id:
            bill_q["site_id"] = site_id
            pay_q["site_id"] = site_id

        bills = await db.bills.find(bill_q, {"_id": 0, "total_amount": 1}).to_list(1000)
        payments_list = await db.payments.find(pay_q, {"_id": 0, "amount": 1}).to_list(1000)

        total_billed = sum(b.get("total_amount", 0) for b in bills)
        total_paid = sum(p2.get("amount", 0) for p2 in payments_list)
        opening = p.get("opening_balance", 0)
        if p.get("opening_balance_type") == "dr":
            opening = -opening
        outstanding = opening + total_billed - total_paid

        if total_billed > 0 or total_paid > 0 or abs(outstanding) > 0:
            results.append({
                "party_id": p["id"],
                "party_name": p["name"],
                "party_type": p["party_type"],
                "opening_balance": opening,
                "total_billed": total_billed,
                "total_paid": total_paid,
                "outstanding": outstanding,
                "bill_count": len(bills),
                "payment_count": len(payments_list),
            })

    results.sort(key=lambda x: abs(x["outstanding"]), reverse=True)
    total_outstanding = sum(r["outstanding"] for r in results)

    return {"data": results, "total_outstanding": total_outstanding}

@api_router.get("/reports/bill-register")
async def report_bill_register(
    site_id: Optional[str] = None,
    party_type: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Bill register report"""
    query = {"company_id": user["company_id"]}
    if site_id:
        query["site_id"] = site_id
    if party_type:
        query["party_type"] = party_type
    if from_date:
        query["bill_date"] = {"$gte": from_date}
    if to_date:
        query.setdefault("bill_date", {})["$lte"] = to_date

    bills = await db.bills.find(query, {"_id": 0}).sort("bill_date", -1).to_list(5000)
    for b in bills:
        site = await db.sites.find_one({"id": b.get("site_id")}, {"_id": 0})
        b["site_name"] = site["name"] if site else None
        party = await db.parties.find_one({"id": b.get("party_id")}, {"_id": 0})
        b["party_name"] = party["name"] if party else None

    total = sum(b.get("total_amount", 0) for b in bills)
    return {"data": bills, "total_amount": total, "count": len(bills)}

@api_router.get("/reports/payment-register")
async def report_payment_register(
    site_id: Optional[str] = None,
    party_type: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Payment register report"""
    query = {"company_id": user["company_id"]}
    if site_id:
        query["site_id"] = site_id
    if party_type:
        query["party_type"] = party_type
    if from_date:
        query["payment_date"] = {"$gte": from_date}
    if to_date:
        query.setdefault("payment_date", {})["$lte"] = to_date

    payments = await db.payments.find(query, {"_id": 0}).sort("payment_date", -1).to_list(5000)
    for p in payments:
        site = await db.sites.find_one({"id": p.get("site_id")}, {"_id": 0})
        p["site_name"] = site["name"] if site else None
        party = await db.parties.find_one({"id": p.get("party_id")}, {"_id": 0})
        p["party_name"] = party["name"] if party else None
        if p.get("bank_account_id"):
            bank = await db.bank_accounts.find_one({"id": p["bank_account_id"]}, {"_id": 0})
            p["bank_name"] = bank["bank_name"] if bank else None

    cash_total = sum(p.get("amount", 0) for p in payments if p.get("is_cash"))
    bank_total = sum(p.get("amount", 0) for p in payments if not p.get("is_cash"))
    return {"data": payments, "total_amount": cash_total + bank_total, "cash_total": cash_total, "bank_total": bank_total, "count": len(payments)}

@api_router.get("/reports/expense-register")
async def report_expense_register(
    site_id: Optional[str] = None,
    category: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Expense register report"""
    query = {"company_id": user["company_id"]}
    if site_id:
        query["site_id"] = site_id
    if category:
        query["category"] = category
    if from_date:
        query["expense_date"] = {"$gte": from_date}
    if to_date:
        query.setdefault("expense_date", {})["$lte"] = to_date

    expenses = await db.expenses.find(query, {"_id": 0}).sort("expense_date", -1).to_list(5000)
    for e in expenses:
        site = await db.sites.find_one({"id": e.get("site_id")}, {"_id": 0})
        e["site_name"] = site["name"] if site else None

    # Group by category
    by_category = {}
    for e in expenses:
        cat = e.get("category", "Other")
        by_category.setdefault(cat, {"total": 0, "count": 0})
        by_category[cat]["total"] += e.get("amount", 0)
        by_category[cat]["count"] += 1

    total = sum(e.get("amount", 0) for e in expenses)
    return {"data": expenses, "total_amount": total, "count": len(expenses), "by_category": by_category}

@api_router.get("/reports/site-profit")
async def report_site_profit(
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Site-wise profit/loss on accrual basis"""
    sites_list = await db.sites.find({"company_id": user["company_id"]}, {"_id": 0}).to_list(100)
    results = []

    for site in sites_list:
        sid = site["id"]
        bill_q = {"company_id": user["company_id"], "site_id": sid}
        expense_q = {"company_id": user["company_id"], "site_id": sid}
        receipt_q = {"company_id": user["company_id"], "site_id": sid}

        if from_date:
            bill_q["bill_date"] = {"$gte": from_date}
            expense_q["expense_date"] = {"$gte": from_date}
            receipt_q["receipt_date"] = {"$gte": from_date}
        if to_date:
            bill_q.setdefault("bill_date", {})["$lte"] = to_date
            expense_q.setdefault("expense_date", {})["$lte"] = to_date
            receipt_q.setdefault("receipt_date", {})["$lte"] = to_date

        bills = await db.bills.find(bill_q, {"_id": 0, "total_amount": 1}).to_list(5000)
        expenses = await db.expenses.find(expense_q, {"_id": 0, "amount": 1}).to_list(5000)
        receipts = await db.govt_receipts.find(receipt_q, {"_id": 0, "gross_amount": 1, "net_amount": 1}).to_list(5000)

        total_bills = sum(b.get("total_amount", 0) for b in bills)
        total_expenses = sum(e.get("amount", 0) for e in expenses)
        total_receipts_gross = sum(r.get("gross_amount", 0) for r in receipts)
        total_receipts_net = sum(r.get("net_amount", 0) for r in receipts)
        total_cost = total_bills + total_expenses
        profit = total_receipts_gross - total_cost

        project = await db.projects.find_one({"id": site.get("project_id")}, {"_id": 0})

        results.append({
            "site_id": sid,
            "site_name": site["name"],
            "project_name": project["name"] if project else None,
            "is_office": site.get("is_office", False),
            "total_bills": total_bills,
            "total_expenses": total_expenses,
            "total_cost": total_cost,
            "gross_receipts": total_receipts_gross,
            "net_receipts": total_receipts_net,
            "profit": profit,
            "margin_percent": round((profit / total_receipts_gross * 100), 1) if total_receipts_gross > 0 else 0,
        })

    total_cost = sum(r["total_cost"] for r in results)
    total_revenue = sum(r["gross_receipts"] for r in results)
    total_profit = sum(r["profit"] for r in results)

    return {"data": results, "summary": {"total_cost": total_cost, "total_revenue": total_revenue, "total_profit": total_profit}}

@api_router.get("/reports/party-outstanding")
async def report_party_outstanding(
    party_type: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Party-wise outstanding report"""
    party_query = {"company_id": user["company_id"], "status": "active"}
    if party_type:
        party_query["party_type"] = party_type

    parties = await db.parties.find(party_query, {"_id": 0}).to_list(1000)
    results = []

    for p in parties:
        bills = await db.bills.find({"company_id": user["company_id"], "party_id": p["id"]}, {"_id": 0, "total_amount": 1, "bill_date": 1}).to_list(1000)
        payments_list = await db.payments.find({"company_id": user["company_id"], "party_id": p["id"]}, {"_id": 0, "amount": 1}).to_list(1000)

        total_billed = sum(b.get("total_amount", 0) for b in bills)
        total_paid = sum(p2.get("amount", 0) for p2 in payments_list)
        opening = p.get("opening_balance", 0)
        if p.get("opening_balance_type") == "dr":
            opening = -opening
        outstanding = opening + total_billed - total_paid

        last_bill_date = max((b.get("bill_date", "") for b in bills), default=None) if bills else None

        results.append({
            "party_id": p["id"],
            "party_name": p["name"],
            "party_type": p["party_type"],
            "total_billed": total_billed,
            "total_paid": total_paid,
            "outstanding": outstanding,
            "last_bill_date": last_bill_date,
        })

    results = [r for r in results if abs(r["outstanding"]) > 0]
    results.sort(key=lambda x: abs(x["outstanding"]), reverse=True)
    return {"data": results}

@api_router.get("/reports/bank-book")
async def report_bank_book(
    bank_account_id: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Bank book report"""
    banks_list = await db.bank_accounts.find({"company_id": user["company_id"], "status": "active"}, {"_id": 0}).to_list(50)
    results = []

    for bank in banks_list:
        if bank_account_id and bank["id"] != bank_account_id:
            continue

        pay_q = {"company_id": user["company_id"], "bank_account_id": bank["id"], "is_cash": False}
        if from_date:
            pay_q["payment_date"] = {"$gte": from_date}
        if to_date:
            pay_q.setdefault("payment_date", {})["$lte"] = to_date

        payments_list = await db.payments.find(pay_q, {"_id": 0}).sort("payment_date", 1).to_list(5000)
        total_out = sum(p.get("amount", 0) for p in payments_list)

        receipt_q = {"company_id": user["company_id"], "bank_account_id": bank["id"]}
        if from_date:
            receipt_q["receipt_date"] = {"$gte": from_date}
        if to_date:
            receipt_q.setdefault("receipt_date", {})["$lte"] = to_date

        receipts = await db.govt_receipts.find(receipt_q, {"_id": 0}).to_list(5000)
        total_in = sum(r.get("net_amount", 0) for r in receipts)

        results.append({
            "bank_id": bank["id"],
            "bank_name": bank["bank_name"],
            "account_no": bank["account_no"],
            "opening_balance": bank.get("opening_balance", 0),
            "total_credits": total_in,
            "total_debits": total_out,
            "closing_balance": bank.get("opening_balance", 0) + total_in - total_out,
            "transaction_count": len(payments_list) + len(receipts),
        })

    return {"data": results}

@api_router.get("/reports/checking-summary")
async def report_checking_summary(user: dict = Depends(get_current_user)):
    """Checking summary - checked vs unchecked counts"""
    collections = {
        "challans": "challans",
        "bills": "bills",
        "payments": "payments",
        "expenses": "expenses",
    }
    results = []
    for label, col_name in collections.items():
        col = db[col_name]
        total = await col.count_documents({"company_id": user["company_id"]})
        unchecked = await col.count_documents({"company_id": user["company_id"], "checked_status": "unchecked"})
        checked = await col.count_documents({"company_id": user["company_id"], "checked_status": "checked"})
        rejected = await col.count_documents({"company_id": user["company_id"], "checked_status": "rejected"})
        results.append({
            "module": label,
            "total": total,
            "unchecked": unchecked,
            "checked": checked,
            "rejected": rejected,
            "check_rate": round((checked / total * 100), 1) if total > 0 else 0,
        })

    return {"data": results}

@api_router.get("/reports/challan-register")
async def report_challan_register(
    site_id: Optional[str] = None,
    status: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Challan register report"""
    query = {"company_id": user["company_id"]}
    if site_id:
        query["site_id"] = site_id
    if status:
        query["status"] = status
    if from_date:
        query["challan_date"] = {"$gte": from_date}
    if to_date:
        query.setdefault("challan_date", {})["$lte"] = to_date

    challans = await db.challans.find(query, {"_id": 0}).sort("challan_date", -1).to_list(5000)
    for c in challans:
        site = await db.sites.find_one({"id": c.get("site_id")}, {"_id": 0})
        c["site_name"] = site["name"] if site else None
        if c.get("party_id"):
            party = await db.parties.find_one({"id": c["party_id"]}, {"_id": 0})
            c["party_name"] = party["name"] if party else None

    total = sum(c.get("total_amount", 0) for c in challans)
    return {"data": challans, "total_amount": total, "count": len(challans)}

# ==================== File Upload ====================

@api_router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user)
):
    """Upload a file"""
    company_folder = UPLOAD_DIR / user["company_id"]
    company_folder.mkdir(exist_ok=True)
    ext = Path(file.filename).suffix
    filename = f"{uuid.uuid4()}{ext}"
    file_path = company_folder / filename
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"filename": filename, "original_name": file.filename, "path": f"/uploads/{user['company_id']}/{filename}", "size": file_path.stat().st_size}

@api_router.post("/{module}/{entity_id}/attachments")
async def add_attachment(
    module: str, entity_id: str,
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user)
):
    """Add attachment to an entity (challan/bill/payment/expense)"""
    module_map = {"challans": db.challans, "bills": db.bills, "payments": db.payments, "expenses": db.expenses}
    collection = module_map.get(module)
    if collection is None:
        raise HTTPException(status_code=400, detail="Invalid module for attachments")
    
    entity = await collection.find_one({"id": entity_id, "company_id": user["company_id"]}, {"_id": 0})
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")
    
    company_folder = UPLOAD_DIR / user["company_id"]
    company_folder.mkdir(exist_ok=True)
    ext = Path(file.filename).suffix
    filename = f"{uuid.uuid4()}{ext}"
    file_path = company_folder / filename
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    attachment = {
        "filename": filename, "original_name": file.filename,
        "path": f"/uploads/{user['company_id']}/{filename}",
        "size": file_path.stat().st_size,
        "uploaded_by": user["id"], "uploaded_at": datetime.now(timezone.utc).isoformat()
    }
    
    await collection.update_one({"id": entity_id}, {"$push": {"attachments": attachment}})
    return {"message": "Attachment added", "attachment": attachment}

@api_router.delete("/{module}/{entity_id}/attachments/{filename}")
async def remove_attachment(
    module: str, entity_id: str, filename: str,
    user: dict = Depends(get_current_user)
):
    """Remove attachment from entity"""
    module_map = {"challans": db.challans, "bills": db.bills, "payments": db.payments, "expenses": db.expenses}
    collection = module_map.get(module)
    if collection is None:
        raise HTTPException(status_code=400, detail="Invalid module")
    
    await collection.update_one(
        {"id": entity_id, "company_id": user["company_id"]},
        {"$pull": {"attachments": {"filename": filename}}}
    )
    # Delete file
    file_path = UPLOAD_DIR / user["company_id"] / filename
    if file_path.exists():
        file_path.unlink()
    return {"message": "Attachment removed"}

@api_router.get("/files/{company_id}/{filename}")
async def serve_file(company_id: str, filename: str):
    """Serve uploaded file"""
    from starlette.responses import FileResponse
    file_path = UPLOAD_DIR / company_id / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path)

# ==================== Health Check ====================

@api_router.get("/")
async def root():
    return {"message": "Construction ERP API", "status": "running"}

@api_router.get("/health")
async def health_check():
    return {"status": "healthy"}

# Include the router in the main app
app.include_router(api_router)

# Include masters router
from routers.masters import router as masters_router
app.include_router(masters_router)

# Include comprehensive reports router
from routers.reports_comprehensive import router as reports_comprehensive_router
app.include_router(reports_comprehensive_router)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
