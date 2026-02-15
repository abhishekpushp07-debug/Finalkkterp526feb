"""
Seed data script for Construction ERP Demo
"""
import asyncio
import random
from datetime import datetime, timezone, timedelta
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
from pathlib import Path
import uuid

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

mongo_url = os.environ['MONGO_URL']
db_name = os.environ['DB_NAME']

# Password hash for "password123" using bcrypt
PASSWORD_HASH = "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.qxdLpMjmvPfKrS"

async def seed_data():
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]
    
    print("Starting seed data creation...")
    
    # Create demo company
    company_id = str(uuid.uuid4())
    company = {
        "id": company_id,
        "name": "Sharma Construction Pvt Ltd",
        "code": "1234",
        "phone": "9876543210",
        "address": "45, Industrial Area, Phase 2, Delhi",
        "gstin": "07AABCS1234A1Z5",
        "pan": "AABCS1234A",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Check if company already exists
    existing = await db.companies.find_one({"code": "1234"})
    if existing:
        print("Demo data already exists. Skipping...")
        client.close()
        return
    
    await db.companies.insert_one(company)
    print(f"Created company: {company['name']} (Code: {company['code']})")
    
    # Create default permissions
    from auth import DEFAULT_PERMISSIONS, DEFAULT_DESIGNATIONS
    
    for perm in DEFAULT_PERMISSIONS:
        perm_doc = {
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            **perm
        }
        await db.permissions.insert_one(perm_doc)
    print("Created permissions")
    
    # Create designations
    designation_ids = {}
    for desig in DEFAULT_DESIGNATIONS:
        desig_doc = {
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            "name": desig["name"],
            "description": desig["description"],
            "is_admin": desig["is_admin"],
            "permissions": desig["permissions"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        designation_ids[desig["name"]] = desig_doc["id"]
        await db.designations.insert_one(desig_doc)
    print("Created designations")
    
    # Create owner user
    owner_id = str(uuid.uuid4())
    owner = {
        "id": owner_id,
        "company_id": company_id,
        "phone": "9876543210",
        "password_hash": PASSWORD_HASH,
        "name": "Rajesh Sharma",
        "designation_id": designation_ids.get("Super Admin"),
        "assigned_site_ids": [],
        "status": "approved",
        "is_owner": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.users.insert_one(owner)
    print(f"Created owner: {owner['name']} (Phone: {owner['phone']})")
    
    # Create projects
    projects = [
        {"name": "Highway NH-48 Extension", "code": "NH48", "client_name": "NHAI", "work_order_value": 250000000},
        {"name": "Metro Phase 3 Station", "code": "METRO3", "client_name": "DMRC", "work_order_value": 180000000},
        {"name": "Airport Terminal Building", "code": "APT", "client_name": "AAI", "work_order_value": 320000000},
    ]
    
    project_ids = []
    for proj in projects:
        proj_doc = {
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            "name": proj["name"],
            "code": proj["code"],
            "client_name": proj["client_name"],
            "work_order_value": proj["work_order_value"],
            "status": "active",
            "created_by": owner_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        project_ids.append(proj_doc["id"])
        await db.projects.insert_one(proj_doc)
    print(f"Created {len(projects)} projects")
    
    # Create sites
    sites_data = [
        {"project_idx": 0, "name": "NH48 - Km 45 to 50", "code": "NH48-KM45"},
        {"project_idx": 0, "name": "NH48 - Km 50 to 55", "code": "NH48-KM50"},
        {"project_idx": 1, "name": "Metro Station - Sector 12", "code": "MS-S12"},
        {"project_idx": 1, "name": "Metro Depot", "code": "MS-DEPOT"},
        {"project_idx": 2, "name": "Terminal Building - Wing A", "code": "APT-WA"},
        {"project_idx": 2, "name": "Terminal Building - Wing B", "code": "APT-WB"},
    ]
    
    # Add office site first
    office_project_id = project_ids[0]
    office_site = {
        "id": str(uuid.uuid4()),
        "company_id": company_id,
        "project_id": office_project_id,
        "name": "OFFICE",
        "code": "OFFICE",
        "is_office": True,
        "status": "active",
        "created_by": owner_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    await db.sites.insert_one(office_site)
    
    site_ids = [office_site["id"]]
    for site in sites_data:
        site_doc = {
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            "project_id": project_ids[site["project_idx"]],
            "name": site["name"],
            "code": site["code"],
            "is_office": False,
            "status": "active",
            "created_by": owner_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        site_ids.append(site_doc["id"])
        await db.sites.insert_one(site_doc)
    print(f"Created {len(sites_data) + 1} sites (including OFFICE)")
    
    # Create suppliers (20)
    supplier_names = [
        "Tata Steel Ltd", "ACC Cement", "Ultratech Cement", "JSW Steel",
        "Ambuja Cement", "Dalmia Cement", "India Cements", "Shree Cement",
        "Jindal Steel", "SAIL", "Birla Corporation", "JK Cement",
        "Prism Johnson", "Ramco Cement", "Star Cement", "OCL India",
        "Zuari Cement", "Heidelberg Cement", "Chettinad Cement", "NCL Industries"
    ]
    
    supplier_ids = []
    for i, name in enumerate(supplier_names):
        party = {
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            "party_type": "supplier",
            "name": name,
            "code": f"SUP{i+1:03d}",
            "phone": f"98{random.randint(10000000, 99999999)}",
            "gstin": f"07AABCT{random.randint(1000, 9999)}T1Z{random.randint(0,9)}",
            "opening_balance": random.randint(0, 5000000),
            "opening_balance_type": "cr",
            "status": "active",
            "created_by": owner_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        supplier_ids.append(party["id"])
        await db.parties.insert_one(party)
    print(f"Created {len(supplier_names)} suppliers")
    
    # Create subcontractors (10)
    subcontractor_names = [
        "Sharma Civil Works", "Gupta Infrastructure", "Singh Constructions",
        "Patel Builders", "Kumar Civil", "Agarwal Contractors",
        "Mishra Engineering", "Verma Infrastructure", "Jain Constructions", "Mehta Civil"
    ]
    
    subcontractor_ids = []
    for i, name in enumerate(subcontractor_names):
        party = {
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            "party_type": "subcontractor",
            "name": name,
            "code": f"SUB{i+1:03d}",
            "phone": f"99{random.randint(10000000, 99999999)}",
            "opening_balance": random.randint(0, 2000000),
            "opening_balance_type": "cr",
            "status": "active",
            "created_by": owner_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        subcontractor_ids.append(party["id"])
        await db.parties.insert_one(party)
    print(f"Created {len(subcontractor_names)} subcontractors")
    
    # Create labour contractors (5)
    labour_names = [
        "Yadav Labour Supply", "Rajput Manpower", "Thakur Labour Services",
        "Choudhary Workers", "Tiwari Manpower Agency"
    ]
    
    labour_ids = []
    for i, name in enumerate(labour_names):
        party = {
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            "party_type": "labour_contractor",
            "name": name,
            "code": f"LAB{i+1:03d}",
            "phone": f"97{random.randint(10000000, 99999999)}",
            "status": "active",
            "created_by": owner_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        labour_ids.append(party["id"])
        await db.parties.insert_one(party)
    print(f"Created {len(labour_names)} labour contractors")
    
    # Create staff (50)
    staff_first_names = ["Amit", "Sanjay", "Ravi", "Manoj", "Suresh", "Rakesh", "Vijay", "Ajay", "Deepak", "Anil"]
    staff_last_names = ["Kumar", "Singh", "Sharma", "Verma", "Gupta", "Patel", "Mishra", "Yadav", "Joshi", "Tiwari"]
    
    staff_ids = []
    for i in range(50):
        first = random.choice(staff_first_names)
        last = random.choice(staff_last_names)
        party = {
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            "party_type": "staff",
            "name": f"{first} {last}",
            "code": f"EMP{i+1:03d}",
            "phone": f"96{random.randint(10000000, 99999999)}",
            "status": "active",
            "created_by": owner_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        staff_ids.append(party["id"])
        await db.parties.insert_one(party)
    print(f"Created 50 staff parties")
    
    # Create banks (3)
    banks = [
        {"bank_name": "State Bank of India", "account_name": "Sharma Construction", "account_no": "10234567890", "ifsc_code": "SBIN0001234", "branch": "Industrial Area"},
        {"bank_name": "HDFC Bank", "account_name": "Sharma Construction Pvt Ltd", "account_no": "50100123456789", "ifsc_code": "HDFC0001234", "branch": "Connaught Place"},
        {"bank_name": "ICICI Bank", "account_name": "Sharma Construction", "account_no": "123456789012", "ifsc_code": "ICIC0001234", "branch": "Nehru Place"},
    ]
    
    bank_ids = []
    for bank in banks:
        bank_doc = {
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            **bank,
            "opening_balance": random.randint(1000000, 10000000),
            "status": "active",
            "created_by": owner_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        bank_ids.append(bank_doc["id"])
        await db.bank_accounts.insert_one(bank_doc)
    print(f"Created {len(banks)} bank accounts")
    
    # Create items (materials)
    items = [
        {"name": "OPC Cement 43 Grade", "unit": "bag", "category": "Cement"},
        {"name": "PPC Cement", "unit": "bag", "category": "Cement"},
        {"name": "TMT Steel 8mm", "unit": "kg", "category": "Steel"},
        {"name": "TMT Steel 10mm", "unit": "kg", "category": "Steel"},
        {"name": "TMT Steel 12mm", "unit": "kg", "category": "Steel"},
        {"name": "River Sand", "unit": "cum", "category": "Aggregates"},
        {"name": "Crushed Stone 20mm", "unit": "cum", "category": "Aggregates"},
        {"name": "Brick (1st Class)", "unit": "nos", "category": "Masonry"},
        {"name": "RMC M25", "unit": "cum", "category": "Concrete"},
        {"name": "RMC M30", "unit": "cum", "category": "Concrete"},
        {"name": "Shuttering Plywood", "unit": "sqft", "category": "Formwork"},
        {"name": "MS Plates 6mm", "unit": "kg", "category": "Steel"},
        {"name": "Binding Wire", "unit": "kg", "category": "Steel"},
        {"name": "PVC Pipe 4 inch", "unit": "mtr", "category": "Plumbing"},
        {"name": "Electrical Wire 2.5mm", "unit": "mtr", "category": "Electrical"},
    ]
    
    item_ids = []
    for i, item in enumerate(items):
        item_doc = {
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            **item,
            "code": f"ITM{i+1:03d}",
            "status": "active",
            "created_by": owner_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        item_ids.append(item_doc["id"])
        await db.items.insert_one(item_doc)
    print(f"Created {len(items)} items")
    
    # Create some challans
    challan_count = 1
    for i in range(20):
        site_id = random.choice(site_ids[1:])  # Exclude office
        site = await db.sites.find_one({"id": site_id}, {"_id": 0})
        supplier_id = random.choice(supplier_ids)
        
        line_items = []
        num_items = random.randint(1, 4)
        total = 0
        for _ in range(num_items):
            item = random.choice(items)
            qty = random.randint(10, 500)
            rate = random.randint(50, 5000)
            amount = qty * rate
            total += amount
            line_items.append({
                "item_name": item["name"],
                "unit": item["unit"],
                "quantity": qty,
                "rate": rate,
                "amount": amount
            })
        
        days_ago = random.randint(1, 30)
        challan_date = (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime("%Y-%m-%d")
        
        challan = {
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            "challan_no": f"CH{challan_count:05d}/2025-26",
            "challan_date": challan_date,
            "site_id": site_id,
            "project_id": site["project_id"],
            "party_id": supplier_id,
            "party_type": "supplier",
            "vehicle_no": f"DL{random.randint(1,99):02d}AB{random.randint(1000,9999)}",
            "line_items": line_items,
            "total_amount": total,
            "status": random.choice(["submitted", "office_edited", "approved", "converted"]),
            "checked_status": random.choice(["unchecked", "checked"]),
            "created_by": owner_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.challans.insert_one(challan)
        challan_count += 1
    print(f"Created 20 challans")
    
    # Create some bills
    bill_count = 1
    for i in range(15):
        site_id = random.choice(site_ids)
        site = await db.sites.find_one({"id": site_id}, {"_id": 0})
        
        bill_type = random.choice(["supplier_bill", "subcontractor_bill", "labour_bill"])
        if bill_type == "supplier_bill":
            party_id = random.choice(supplier_ids)
            party_type = "supplier"
        elif bill_type == "subcontractor_bill":
            party_id = random.choice(subcontractor_ids)
            party_type = "subcontractor"
        else:
            party_id = random.choice(labour_ids)
            party_type = "labour_contractor"
        
        amount = random.randint(50000, 2000000)
        days_ago = random.randint(1, 30)
        
        bill = {
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            "bill_no": f"BILL{bill_count:05d}/2025-26",
            "bill_date": (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime("%Y-%m-%d"),
            "bill_type": bill_type,
            "site_id": site_id,
            "project_id": site["project_id"],
            "party_id": party_id,
            "party_type": party_type,
            "line_items": [{"item_name": "As per work order", "quantity": 1, "rate": amount, "amount": amount, "total_amount": amount}],
            "subtotal": amount,
            "tax_amount": 0,
            "total_amount": amount,
            "checked_status": random.choice(["unchecked", "checked"]),
            "created_by": owner_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.bills.insert_one(bill)
        bill_count += 1
    print(f"Created 15 bills")
    
    # Create some payments
    payment_count = 1
    for i in range(10):
        site_id = random.choice(site_ids)
        site = await db.sites.find_one({"id": site_id}, {"_id": 0})
        
        payment_type = random.choice(["supplier_payment", "subcontractor_payment", "labour_payment"])
        if payment_type == "supplier_payment":
            party_id = random.choice(supplier_ids)
            party_type = "supplier"
        elif payment_type == "subcontractor_payment":
            party_id = random.choice(subcontractor_ids)
            party_type = "subcontractor"
        else:
            party_id = random.choice(labour_ids)
            party_type = "labour_contractor"
        
        amount = random.randint(50000, 1000000)
        days_ago = random.randint(1, 30)
        
        payment = {
            "id": str(uuid.uuid4()),
            "company_id": company_id,
            "payment_no": f"PAY{payment_count:05d}/2025-26",
            "payment_date": (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime("%Y-%m-%d"),
            "payment_type": payment_type,
            "site_id": site_id,
            "project_id": site["project_id"],
            "party_id": party_id,
            "party_type": party_type,
            "bank_account_id": random.choice(bank_ids),
            "is_cash": random.choice([True, False]),
            "amount": amount,
            "reference_no": f"REF{random.randint(100000, 999999)}",
            "checked_status": random.choice(["unchecked", "checked"]),
            "created_by": owner_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await db.payments.insert_one(payment)
        payment_count += 1
    print(f"Created 10 payments")
    
    print("\n" + "="*50)
    print("DEMO DATA CREATED SUCCESSFULLY!")
    print("="*50)
    print(f"\nLogin Credentials:")
    print(f"  Company Code: 1234")
    print(f"  Phone: 9876543210")
    print(f"  Password: password123")
    print("="*50)
    
    client.close()

if __name__ == "__main__":
    asyncio.run(seed_data())
