"""
Authentication and Authorization utilities
"""
from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
import os
from typing import Optional
from models import User, Designation

# bcrypt directly (passlib is unmaintained: crypt deprecation + bcrypt 4 version warning); same $2b$ hashes, cost 12
BCRYPT_ROUNDS = 12

# JWT settings
SECRET_KEY = os.environ.get("JWT_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY environment variable is required")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8")[:72], bcrypt.gensalt(BCRYPT_ROUNDS)).decode("ascii")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    if not plain_password or not hashed_password:
        return False
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8")[:72], hashed_password.encode("ascii"))
    except ValueError:
        return False

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(hours=ACCESS_TOKEN_EXPIRE_HOURS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.PyJWTError:
        return None

# Default permissions for the system
DEFAULT_PERMISSIONS = [
    # Challan permissions
    {"code": "challan_create", "name": "Create Challan", "module": "challan", "description": "Can create new challans"},
    {"code": "challan_view", "name": "View Challans", "module": "challan", "description": "Can view challans"},
    {"code": "challan_edit", "name": "Edit Challan", "module": "challan", "description": "Can edit challans"},
    {"code": "challan_delete", "name": "Delete Challan", "module": "challan", "description": "Can delete challans"},
    {"code": "challan_approve", "name": "Approve Challan", "module": "challan", "description": "Can approve challans"},
    {"code": "challan_convert", "name": "Convert to Bill", "module": "challan", "description": "Can convert challans to bills"},
    
    # Bill permissions
    {"code": "bill_create", "name": "Create Bill", "module": "bill", "description": "Can create bills"},
    {"code": "bill_view", "name": "View Bills", "module": "bill", "description": "Can view bills"},
    {"code": "bill_edit", "name": "Edit Bill", "module": "bill", "description": "Can edit bills"},
    {"code": "bill_delete", "name": "Delete Bill", "module": "bill", "description": "Can delete bills"},
    {"code": "bill_approve", "name": "Approve Bill", "module": "bill", "description": "Can approve bills"},
    
    # Payment permissions
    {"code": "payment_create", "name": "Create Payment", "module": "payment", "description": "Can create payments"},
    {"code": "payment_view", "name": "View Payments", "module": "payment", "description": "Can view payments"},
    {"code": "payment_edit", "name": "Edit Payment", "module": "payment", "description": "Can edit payments"},
    {"code": "payment_delete", "name": "Delete Payment", "module": "payment", "description": "Can delete payments"},
    {"code": "payment_approve", "name": "Approve Payment", "module": "payment", "description": "Can approve payments"},
    
    # Expense permissions
    {"code": "expense_create", "name": "Create Expense", "module": "expense", "description": "Can create expenses"},
    {"code": "expense_view", "name": "View Expenses", "module": "expense", "description": "Can view expenses"},
    {"code": "expense_edit", "name": "Edit Expense", "module": "expense", "description": "Can edit expenses"},
    {"code": "expense_delete", "name": "Delete Expense", "module": "expense", "description": "Can delete expenses"},
    
    # Receipt permissions
    {"code": "receipt_create", "name": "Create Receipt", "module": "receipt", "description": "Can create govt receipts"},
    {"code": "receipt_view", "name": "View Receipts", "module": "receipt", "description": "Can view receipts"},
    {"code": "receipt_edit", "name": "Edit Receipt", "module": "receipt", "description": "Can edit receipts"},
    
    # Checking permissions
    {"code": "checking_verify", "name": "Verify Entries", "module": "checking", "description": "Can verify/check entries"},
    {"code": "checking_view", "name": "View Checking Dashboard", "module": "checking", "description": "Can view checking dashboard"},
    
    # Master permissions
    {"code": "master_site", "name": "Manage Sites", "module": "master", "description": "Can manage sites"},
    {"code": "master_project", "name": "Manage Projects", "module": "master", "description": "Can manage projects"},
    {"code": "master_party", "name": "Manage Parties", "module": "master", "description": "Can manage parties"},
    {"code": "master_item", "name": "Manage Items", "module": "master", "description": "Can manage items"},
    {"code": "master_bank", "name": "Manage Banks", "module": "master", "description": "Can manage bank accounts"},
    
    # User management
    {"code": "user_manage", "name": "Manage Users", "module": "user", "description": "Can manage users"},
    {"code": "user_approve", "name": "Approve Users", "module": "user", "description": "Can approve new users"},
    {"code": "designation_manage", "name": "Manage Designations", "module": "user", "description": "Can manage designations"},
    
    # Reports
    {"code": "report_view", "name": "View Reports", "module": "report", "description": "Can view reports"},
    {"code": "report_export", "name": "Export Reports", "module": "report", "description": "Can export reports"},
    
    # Ledger
    {"code": "ledger_view", "name": "View Ledgers", "module": "ledger", "description": "Can view ledgers"},
    
    # Audit
    {"code": "audit_view", "name": "View Audit Log", "module": "audit", "description": "Can view audit logs"},
    
    # Loan & Interest
    {"code": "loan_manage", "name": "Manage Loans", "module": "loan", "description": "Can manage loans"},
    {"code": "loan_view", "name": "View Loans", "module": "loan", "description": "Can view loans"},
    
    # Advance/Imprest
    {"code": "advance_create", "name": "Create Advance", "module": "advance", "description": "Can create staff advances"},
    {"code": "advance_view", "name": "View Advances", "module": "advance", "description": "Can view advances"},

    # Salary
    {"code": "salary_create", "name": "Create Salary", "module": "salary", "description": "Can create salary entries"},
    {"code": "salary_view", "name": "View Salaries", "module": "salary", "description": "Can view salary entries"},

    # FD & BG
    {"code": "fd_manage", "name": "Manage FD", "module": "fd", "description": "Can create/close fixed deposits"},
    {"code": "fd_view", "name": "View FD", "module": "fd", "description": "Can view fixed deposits"},
    {"code": "bg_manage", "name": "Manage BG", "module": "bg", "description": "Can create/close bank guarantees"},
    {"code": "bg_view", "name": "View BG", "module": "bg", "description": "Can view bank guarantees"},

    # P2
    {"code": "p2_manage", "name": "Manage P2", "module": "p2", "description": "Can create P2 deals"},
    {"code": "p2_view", "name": "View P2", "module": "p2", "description": "Can view P2 deals"},

    # Roznamcha
    {"code": "roznamcha_manage", "name": "Manage Roznamcha", "module": "roznamcha", "description": "Can manage wallets and entries"},
    {"code": "roznamcha_view", "name": "View Roznamcha", "module": "roznamcha", "description": "Can view roznamcha data"},

    # Site Transfers
    {"code": "site_transfer_create", "name": "Create Site Transfer", "module": "site_transfer", "description": "Can create transfers"},
    {"code": "site_transfer_view", "name": "View Site Transfers", "module": "site_transfer", "description": "Can view transfers"},

    # Export
    {"code": "export_data", "name": "Export Data", "module": "export", "description": "Can export data to CSV/Excel/PDF"},
]

# Default designations with their permissions
DEFAULT_DESIGNATIONS = [
    {
        "name": "Super Admin",
        "description": "Full system access",
        "is_admin": True,
        "permissions": [p["code"] for p in DEFAULT_PERMISSIONS]
    },
    {
        "name": "Central Office Admin",
        "description": "Full office access",
        "is_admin": True,
        "permissions": [p["code"] for p in DEFAULT_PERMISSIONS]
    },
    {
        "name": "Accounts Manager",
        "description": "Create/approve bills, payments, expenses, reports",
        "is_admin": False,
        "permissions": [
            "challan_view", "challan_edit", "challan_approve", "challan_convert",
            "bill_create", "bill_view", "bill_edit", "bill_approve",
            "payment_create", "payment_view", "payment_edit", "payment_approve",
            "expense_create", "expense_view", "expense_edit",
            "receipt_create", "receipt_view", "receipt_edit",
            "checking_view",
            "report_view", "report_export",
            "ledger_view",
            "loan_manage", "loan_view",
            "advance_create", "advance_view"
        ]
    },
    {
        "name": "Challan Section",
        "description": "Edit challans, convert to bills, cannot make payments",
        "is_admin": False,
        "permissions": [
            "challan_view", "challan_edit", "challan_approve", "challan_convert",
            "bill_create", "bill_view", "bill_edit",
            "checking_view",
            "ledger_view"
        ]
    },
    {
        "name": "Checker/Verifier",
        "description": "Can mark checked/unchecked + comment",
        "is_admin": False,
        "permissions": [
            "challan_view", "bill_view", "payment_view", "expense_view", "receipt_view",
            "checking_verify", "checking_view",
            "ledger_view"
        ]
    },
    {
        "name": "Site Supervisor",
        "description": "Can create challan only for their site; view own site ledgers",
        "is_admin": False,
        "permissions": [
            "challan_create", "challan_view",
            "ledger_view"
        ]
    },
    {
        "name": "Management/Viewer",
        "description": "Read-only dashboards & reports",
        "is_admin": False,
        "permissions": [
            "challan_view", "bill_view", "payment_view", "expense_view", "receipt_view",
            "checking_view",
            "report_view",
            "ledger_view",
            "loan_view", "advance_view"
        ]
    }
]

def check_permission(user_permissions: list, required_permission: str) -> bool:
    """Check if user has a specific permission"""
    return required_permission in user_permissions
