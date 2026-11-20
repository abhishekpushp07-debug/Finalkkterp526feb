"""
Seed data for Smart Masters
Run after initial company setup to populate master data
"""
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone
import uuid
import os

from dotenv import load_dotenv
from pathlib import Path
load_dotenv(Path(__file__).parent / '.env')

mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
db_name = os.environ.get('DB_NAME', 'test_database')

# Standard Units of Measurement
STANDARD_UNITS = [
    # Weight
    {"name": "Kilogram", "symbol": "Kg", "unit_type": "weight", "conversion_factor": 1.0},
    {"name": "Metric Ton", "symbol": "MT", "unit_type": "weight", "conversion_factor": 1000.0},
    {"name": "Quintal", "symbol": "Qtl", "unit_type": "weight", "conversion_factor": 100.0},
    {"name": "Gram", "symbol": "gm", "unit_type": "weight", "conversion_factor": 0.001},
    # Volume
    {"name": "Cubic Meter", "symbol": "Cum", "unit_type": "volume", "conversion_factor": 1.0},
    {"name": "Cubic Feet", "symbol": "Cft", "unit_type": "volume", "conversion_factor": 0.0283},
    {"name": "Liter", "symbol": "Ltr", "unit_type": "volume", "conversion_factor": 0.001},
    # Count
    {"name": "Numbers", "symbol": "Nos", "unit_type": "count", "conversion_factor": 1.0},
    {"name": "Pieces", "symbol": "Pcs", "unit_type": "count", "conversion_factor": 1.0},
    {"name": "Bags", "symbol": "Bags", "unit_type": "count", "conversion_factor": 1.0},
    {"name": "Bundles", "symbol": "Bdl", "unit_type": "count", "conversion_factor": 1.0},
    {"name": "Dozen", "symbol": "Dzn", "unit_type": "count", "conversion_factor": 12.0},
    {"name": "Packets", "symbol": "Pkt", "unit_type": "count", "conversion_factor": 1.0},
    {"name": "Boxes", "symbol": "Box", "unit_type": "count", "conversion_factor": 1.0},
    # Length
    {"name": "Meter", "symbol": "Mtr", "unit_type": "length", "conversion_factor": 1.0},
    {"name": "Running Meter", "symbol": "Rmt", "unit_type": "length", "conversion_factor": 1.0},
    {"name": "Feet", "symbol": "Ft", "unit_type": "length", "conversion_factor": 0.3048},
    {"name": "Inch", "symbol": "In", "unit_type": "length", "conversion_factor": 0.0254},
    {"name": "Kilometer", "symbol": "Km", "unit_type": "length", "conversion_factor": 1000.0},
    # Area
    {"name": "Square Meter", "symbol": "Sqm", "unit_type": "area", "conversion_factor": 1.0},
    {"name": "Square Feet", "symbol": "Sqft", "unit_type": "area", "conversion_factor": 0.0929},
    # Time-based
    {"name": "Hours", "symbol": "Hrs", "unit_type": "time", "conversion_factor": 1.0},
    {"name": "Days", "symbol": "Days", "unit_type": "time", "conversion_factor": 24.0},
    {"name": "Trips", "symbol": "Trips", "unit_type": "count", "conversion_factor": 1.0},
    # Special
    {"name": "Lump Sum", "symbol": "LS", "unit_type": "lumpsum", "conversion_factor": 1.0},
    {"name": "Set", "symbol": "Set", "unit_type": "count", "conversion_factor": 1.0},
]

# Item Categories
ITEM_CATEGORIES = [
    {"name": "Cement & Concrete", "code": "CEM"},
    {"name": "Steel & Iron", "code": "STL"},
    {"name": "Sand & Aggregates", "code": "AGG"},
    {"name": "Bricks & Blocks", "code": "BRK"},
    {"name": "Electrical", "code": "ELE"},
    {"name": "Plumbing", "code": "PLB"},
    {"name": "Hardware", "code": "HRD"},
    {"name": "Paints & Finishes", "code": "PNT"},
    {"name": "Wood & Timber", "code": "WOD"},
    {"name": "Glass & Glazing", "code": "GLS"},
    {"name": "Tiles & Flooring", "code": "TIL"},
    {"name": "Safety Equipment", "code": "SAF"},
    {"name": "Tools & Machinery", "code": "TOL"},
    {"name": "Fuel & Lubricants", "code": "FUL"},
    {"name": "Office Supplies", "code": "OFF"},
]

# Standard Expense Categories
EXPENSE_CATEGORIES = [
    {"name": "Fuel & Diesel", "code": "FUEL", "gl_code": "5001"},
    {"name": "Travelling & Conveyance", "code": "TRAV", "gl_code": "5002", "is_reimbursable": True},
    {"name": "Site Welfare", "code": "WELF", "gl_code": "5003"},
    {"name": "Repairs & Maintenance", "code": "REPR", "gl_code": "5004"},
    {"name": "Electricity & Water", "code": "UTIL", "gl_code": "5005"},
    {"name": "Telephone & Internet", "code": "COMM", "gl_code": "5006"},
    {"name": "Stationery & Printing", "code": "STAT", "gl_code": "5007"},
    {"name": "Rent & Rates", "code": "RENT", "gl_code": "5008"},
    {"name": "Insurance", "code": "INSR", "gl_code": "5009"},
    {"name": "Legal & Professional", "code": "LEGL", "gl_code": "5010", "requires_approval": True},
    {"name": "Petty Cash", "code": "PCSH", "gl_code": "5011"},
    {"name": "Medical & First Aid", "code": "MEDI", "gl_code": "5012"},
    {"name": "Refreshments & Tea", "code": "REFR", "gl_code": "5013"},
    {"name": "Security & Watchman", "code": "SECU", "gl_code": "5014"},
    {"name": "Testing & Quality", "code": "TEST", "gl_code": "5015"},
    {"name": "Miscellaneous", "code": "MISC", "gl_code": "5099"},
]

# Labour Categories
LABOUR_CATEGORIES = [
    {"name": "Mistry / Mason", "code": "MSTY", "daily_rate": 800.0, "overtime_rate": 100.0},
    {"name": "Helper / Mazdoor", "code": "HLPR", "daily_rate": 450.0, "overtime_rate": 60.0},
    {"name": "Carpenter", "code": "CARP", "daily_rate": 750.0, "overtime_rate": 95.0},
    {"name": "Welder", "code": "WELD", "daily_rate": 850.0, "overtime_rate": 110.0},
    {"name": "Electrician", "code": "ELEC", "daily_rate": 800.0, "overtime_rate": 100.0},
    {"name": "Plumber", "code": "PLUM", "daily_rate": 750.0, "overtime_rate": 95.0},
    {"name": "Painter", "code": "PNTR", "daily_rate": 700.0, "overtime_rate": 90.0},
    {"name": "Bar Bender", "code": "BRBD", "daily_rate": 750.0, "overtime_rate": 95.0},
    {"name": "Shuttering Worker", "code": "SHUT", "daily_rate": 700.0, "overtime_rate": 90.0},
    {"name": "Operator (JCB/Crane)", "code": "OPER", "daily_rate": 1000.0, "overtime_rate": 130.0},
    {"name": "Driver", "code": "DRVR", "daily_rate": 600.0, "overtime_rate": 80.0},
    {"name": "Supervisor", "code": "SUPV", "daily_rate": 1200.0, "overtime_rate": 150.0},
]

# Common HSN Codes for Construction
HSN_CODES = [
    {"code": "2523", "description": "Portland cement, aluminous cement", "gst_rate": 28.0},
    {"code": "7213", "description": "TMT Bars & Rods", "gst_rate": 18.0},
    {"code": "7214", "description": "Other bars and rods of iron/steel", "gst_rate": 18.0},
    {"code": "2505", "description": "Natural sands of all kinds", "gst_rate": 5.0},
    {"code": "2517", "description": "Pebbles, gravel, crushed stone", "gst_rate": 5.0},
    {"code": "6901", "description": "Bricks, blocks, tiles - siliceous", "gst_rate": 5.0},
    {"code": "6904", "description": "Ceramic building bricks", "gst_rate": 5.0},
    {"code": "4403", "description": "Wood in the rough", "gst_rate": 18.0},
    {"code": "4407", "description": "Wood sawn or chipped", "gst_rate": 18.0},
    {"code": "2710", "description": "Petroleum oils - diesel, petrol", "gst_rate": 18.0},
    {"code": "8544", "description": "Insulated wire, cable", "gst_rate": 18.0},
    {"code": "3925", "description": "Plastic building articles", "gst_rate": 18.0},
    {"code": "6907", "description": "Ceramic tiles and flags", "gst_rate": 18.0},
    {"code": "3209", "description": "Paints and varnishes", "gst_rate": 28.0},
    {"code": "7318", "description": "Screws, bolts, nuts, washers", "gst_rate": 18.0},
]

# Vehicle Types
VEHICLE_TYPES = ["truck", "tipper", "jcb", "mixer", "crane", "dumper", "car", "bike", "auto"]

# Equipment Types
EQUIPMENT_TYPES = [
    {"name": "JCB / Excavator", "type": "heavy", "hourly_rate": 1200.0, "daily_rate": 8000.0},
    {"name": "Concrete Mixer", "type": "heavy", "hourly_rate": 400.0, "daily_rate": 2500.0},
    {"name": "Vibrator", "type": "light", "hourly_rate": 100.0, "daily_rate": 600.0},
    {"name": "Bar Cutting Machine", "type": "light", "hourly_rate": 150.0, "daily_rate": 800.0},
    {"name": "Bar Bending Machine", "type": "light", "hourly_rate": 150.0, "daily_rate": 800.0},
    {"name": "Welding Machine", "type": "light", "hourly_rate": 100.0, "daily_rate": 500.0},
    {"name": "Crane", "type": "heavy", "hourly_rate": 2000.0, "daily_rate": 15000.0},
    {"name": "Tower Crane", "type": "heavy", "hourly_rate": 3000.0, "daily_rate": 20000.0},
    {"name": "Batching Plant", "type": "heavy", "hourly_rate": 5000.0, "daily_rate": 35000.0},
    {"name": "Water Pump", "type": "light", "hourly_rate": 50.0, "daily_rate": 300.0},
    {"name": "Generator", "type": "heavy", "hourly_rate": 300.0, "daily_rate": 2000.0},
    {"name": "Scaffolding Set", "type": "tools", "hourly_rate": 0.0, "daily_rate": 500.0},
]

RETIRED = ("Retired for good (owner rule, 2026-11): SitePe never fills units, item categories, items or parties by itself. "
           "Every master is made by the owner on the Data Masters screens.")


async def seed_masters_for_company(company_id: str, user_id: str):
    """Retired: kept only so that an old command fails loudly instead of filling a company."""
    raise RuntimeError(RETIRED)
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Seed Units
    print("Seeding units...")
    for unit_data in STANDARD_UNITS:
        existing = await db.units.find_one({"company_id": company_id, "symbol": unit_data["symbol"]})
        if not existing:
            unit = {
                "id": str(uuid.uuid4()),
                "company_id": company_id,
                "status": "active",
                "created_by": user_id,
                "created_at": now,
                "updated_at": now,
                **unit_data
            }
            await db.units.insert_one(unit)
    
    # Seed Item Categories
    print("Seeding item categories...")
    for cat_data in ITEM_CATEGORIES:
        existing = await db.item_categories.find_one({"company_id": company_id, "code": cat_data["code"]})
        if not existing:
            category = {
                "id": str(uuid.uuid4()),
                "company_id": company_id,
                "status": "active",
                "created_by": user_id,
                "created_at": now,
                "updated_at": now,
                **cat_data
            }
            await db.item_categories.insert_one(category)
    
    # Seed Expense Categories
    print("Seeding expense categories...")
    for exp_data in EXPENSE_CATEGORIES:
        existing = await db.expense_categories.find_one({"company_id": company_id, "code": exp_data["code"]})
        if not existing:
            expense_cat = {
                "id": str(uuid.uuid4()),
                "company_id": company_id,
                "status": "active",
                "created_by": user_id,
                "created_at": now,
                "updated_at": now,
                "is_reimbursable": False,
                "requires_approval": False,
                **exp_data
            }
            await db.expense_categories.insert_one(expense_cat)
    
    # Seed Labour Categories
    print("Seeding labour categories...")
    for lab_data in LABOUR_CATEGORIES:
        existing = await db.labour_categories.find_one({"company_id": company_id, "code": lab_data["code"]})
        if not existing:
            labour_cat = {
                "id": str(uuid.uuid4()),
                "company_id": company_id,
                "status": "active",
                "created_by": user_id,
                "created_at": now,
                "updated_at": now,
                **lab_data
            }
            await db.labour_categories.insert_one(labour_cat)
    
    # Seed HSN Codes
    print("Seeding HSN codes...")
    for hsn_data in HSN_CODES:
        existing = await db.hsn_codes.find_one({"company_id": company_id, "code": hsn_data["code"]})
        if not existing:
            hsn = {
                "id": str(uuid.uuid4()),
                "company_id": company_id,
                "status": "active",
                "created_by": user_id,
                "created_at": now,
                **hsn_data
            }
            await db.hsn_codes.insert_one(hsn)
    
    # Seed Equipment
    print("Seeding equipment types...")
    for equip_data in EQUIPMENT_TYPES:
        existing = await db.equipment.find_one({"company_id": company_id, "name": equip_data["name"]})
        if not existing:
            equipment = {
                "id": str(uuid.uuid4()),
                "company_id": company_id,
                "name": equip_data["name"],
                "code": equip_data["name"][:4].upper(),
                "equipment_type": equip_data["type"],
                "owner_type": "own",
                "hourly_rate": equip_data["hourly_rate"],
                "daily_rate": equip_data["daily_rate"],
                "status": "active",
                "created_by": user_id,
                "created_at": now,
                "updated_at": now
            }
            await db.equipment.insert_one(equipment)
    
    # Create Item-Unit Mappings for existing items
    print("Creating item-unit mappings...")
    items = await db.items.find({"company_id": company_id, "status": "active"}).to_list(1000)
    units = await db.units.find({"company_id": company_id, "status": "active"}).to_list(100)
    
    # Create a unit lookup by symbol
    unit_by_symbol = {u["symbol"].lower(): u for u in units}
    
    for item in items:
        # Check if mapping exists
        existing_mapping = await db.item_unit_mappings.find_one({
            "company_id": company_id,
            "item_id": item["id"],
            "status": "active"
        })
        if not existing_mapping:
            # Try to find matching unit from item's unit field
            item_unit = (item.get("unit") or "nos").lower()
            matching_unit = unit_by_symbol.get(item_unit)
            
            if not matching_unit:
                # Try partial match
                for symbol, unit in unit_by_symbol.items():
                    if item_unit in symbol or symbol in item_unit:
                        matching_unit = unit
                        break
            
            if not matching_unit:
                matching_unit = unit_by_symbol.get("nos")  # default to Numbers
            
            if matching_unit:
                mapping = {
                    "id": str(uuid.uuid4()),
                    "company_id": company_id,
                    "item_id": item["id"],
                    "unit_id": matching_unit["id"],
                    "is_primary": True,
                    "conversion_factor": 1.0,
                    "status": "active",
                    "created_by": user_id,
                    "created_at": now
                }
                await db.item_unit_mappings.insert_one(mapping)
    
    # Create Item-Supplier Mappings based on challan/bill history
    print("Creating item-supplier mappings from transaction history...")
    challans = await db.challans.find({"company_id": company_id}).to_list(1000)
    
    for challan in challans:
        if not challan.get("party_id") or not challan.get("line_items"):
            continue
        
        party = await db.parties.find_one({"id": challan["party_id"], "party_type": "supplier"})
        if not party:
            continue
        
        for line in challan.get("line_items", []):
            if not line.get("item_id"):
                continue
            
            existing = await db.item_supplier_mappings.find_one({
                "company_id": company_id,
                "item_id": line["item_id"],
                "supplier_party_id": challan["party_id"]
            })
            
            if not existing:
                mapping = {
                    "id": str(uuid.uuid4()),
                    "company_id": company_id,
                    "item_id": line["item_id"],
                    "supplier_party_id": challan["party_id"],
                    "last_rate": line.get("rate", 0),
                    "min_order_qty": 0,
                    "lead_time_days": 0,
                    "is_preferred": False,
                    "status": "active",
                    "created_by": user_id,
                    "created_at": now,
                    "updated_at": now
                }
                await db.item_supplier_mappings.insert_one(mapping)
            else:
                # Update last rate if newer
                if line.get("rate", 0) > 0:
                    await db.item_supplier_mappings.update_one(
                        {"id": existing["id"]},
                        {"$set": {"last_rate": line["rate"], "updated_at": now}}
                    )
    
    # Create Site-Party Mappings based on transaction history
    print("Creating site-party mappings from transaction history...")
    for challan in challans:
        if not challan.get("party_id") or not challan.get("site_id"):
            continue
        
        existing = await db.site_party_mappings.find_one({
            "company_id": company_id,
            "site_id": challan["site_id"],
            "party_id": challan["party_id"]
        })
        
        if not existing:
            mapping = {
                "id": str(uuid.uuid4()),
                "company_id": company_id,
                "site_id": challan["site_id"],
                "party_id": challan["party_id"],
                "relationship": challan.get("party_type", "supplier"),
                "is_active": True,
                "created_by": user_id,
                "created_at": now
            }
            await db.site_party_mappings.insert_one(mapping)
    
    client.close()
    print("Master data seeding complete!")

async def main():
    """Retired: see RETIRED."""
    raise SystemExit(RETIRED)
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]
    
    companies = await db.companies.find().to_list(100)
    
    for company in companies:
        print(f"\nSeeding masters for company: {company['name']} ({company['code']})")
        
        # Get owner user
        owner = await db.users.find_one({"company_id": company["id"], "is_owner": True})
        if owner:
            await seed_masters_for_company(company["id"], owner["id"])
        else:
            print(f"  Skipping - no owner found")
    
    client.close()
    print("\n=== All companies seeded ===")

if __name__ == "__main__":
    asyncio.run(main())
