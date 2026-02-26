"""
Golden Dataset v1 — Seed Center
Deterministic, idempotent, chronological seeding for Stage-6 regression testing.

Flow: Masters → Mappings → Challans → Bills (convert+direct) → Payments → Transfers
Every row has seed_run_id + seed_version for rollback.
"""
import uuid
import hashlib
from datetime import datetime, timezone, timedelta

SEED_VERSION = "golden_v1"

def _det_id(name: str) -> str:
    """Deterministic UUID from name — same input = same ID every time."""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"golden_v1.{name}"))

# ══════════════════════════════════════════════
# GOLDEN DATASET DEFINITIONS (deterministic)
# ══════════════════════════════════════════════

SEED_RUN_ID = _det_id("run_golden_v1")

# Phase A: Sites (use existing company, create 2 new sites)
SITES = [
    {"id": _det_id("site_a1"), "name": "SITE_A1 (Civil)", "code": "A1", "is_office": False},
    {"id": _det_id("site_a2"), "name": "SITE_A2 (Finishing)", "code": "A2", "is_office": False},
]

# Phase B: Items (25 items, deterministic)
ITEMS = [
    {"id": _det_id("item_cement"),      "name": "Cement OPC 43",     "code": "CEM001", "unit": "bag", "category": "Cement",     "hsn_code": "2523"},
    {"id": _det_id("item_tmt12"),       "name": "TMT 12mm Fe500D",  "code": "STL001", "unit": "kg",  "category": "Steel",      "hsn_code": "7214"},
    {"id": _det_id("item_tmt16"),       "name": "TMT 16mm Fe500D",  "code": "STL002", "unit": "kg",  "category": "Steel",      "hsn_code": "7214"},
    {"id": _det_id("item_sand"),        "name": "River Sand",       "code": "SND001", "unit": "cum", "category": "Sand",       "hsn_code": "2505"},
    {"id": _det_id("item_bricks"),      "name": "Red Bricks 9x4x3","code": "BRK001", "unit": "nos", "category": "Bricks",     "hsn_code": "6901"},
    {"id": _det_id("item_wire15"),      "name": "Wire 1.5 sqmm",   "code": "ELC001", "unit": "mtr", "category": "Electrical", "hsn_code": "8544"},
    {"id": _det_id("item_wire25"),      "name": "Wire 2.5 sqmm",   "code": "ELC002", "unit": "mtr", "category": "Electrical", "hsn_code": "8544"},
    {"id": _det_id("item_pipe_half"),   "name": "CPVC Pipe 1/2\"",  "code": "PLM001", "unit": "mtr", "category": "Plumbing",   "hsn_code": "3917"},
    {"id": _det_id("item_pipe_one"),    "name": "CPVC Pipe 1\"",    "code": "PLM002", "unit": "mtr", "category": "Plumbing",   "hsn_code": "3917"},
    {"id": _det_id("item_paint_ext"),   "name": "Exterior Paint 20L","code": "PNT001","unit": "nos", "category": "Paint",      "hsn_code": "3209"},
    {"id": _det_id("item_paint_int"),   "name": "Interior Paint 20L","code": "PNT002","unit": "nos", "category": "Paint",      "hsn_code": "3209"},
    {"id": _det_id("item_aggregate20"), "name": "Aggregate 20mm",   "code": "AGG001", "unit": "cum", "category": "Aggregates", "hsn_code": "2517"},
    {"id": _det_id("item_aggregate10"), "name": "Aggregate 10mm",   "code": "AGG002", "unit": "cum", "category": "Aggregates", "hsn_code": "2517"},
    {"id": _det_id("item_binding_wire"),"name": "Binding Wire 18g", "code": "STL003", "unit": "kg",  "category": "Steel",      "hsn_code": "7217"},
    {"id": _det_id("item_nails"),       "name": "Wire Nails 3 inch","code": "HDW001", "unit": "kg",  "category": "Hardware",   "hsn_code": "7317"},
    {"id": _det_id("item_plywood"),     "name": "Plywood 18mm BWR", "code": "FRM001", "unit": "nos", "category": "Formwork",   "hsn_code": "4412"},
    {"id": _det_id("item_shuttering"),  "name": "Shuttering Plate", "code": "FRM002", "unit": "nos", "category": "Formwork",   "hsn_code": "7308"},
    {"id": _det_id("item_pvc_fitting"), "name": "PVC Elbow 1/2\"",  "code": "PLM003", "unit": "nos", "category": "Plumbing",   "hsn_code": "3917"},
    {"id": _det_id("item_mcb"),         "name": "MCB 16A SP",       "code": "ELC003", "unit": "nos", "category": "Electrical", "hsn_code": "8536"},
    {"id": _det_id("item_switch"),      "name": "Modular Switch 6A","code": "ELC004", "unit": "nos", "category": "Electrical", "hsn_code": "8536"},
    {"id": _det_id("item_tile_floor"),  "name": "Floor Tile 2x2 ft","code": "FNS001", "unit": "nos", "category": "Masonry",    "hsn_code": "6908"},
    {"id": _det_id("item_tile_wall"),   "name": "Wall Tile 1x2 ft", "code": "FNS002", "unit": "nos", "category": "Masonry",    "hsn_code": "6908"},
    {"id": _det_id("item_helmet"),      "name": "Safety Helmet ISI", "code": "SAF001","unit": "nos", "category": "Safety",     "hsn_code": "6506"},
    {"id": _det_id("item_safety_net"),  "name": "Safety Net Green",  "code": "SAF002","unit": "sqm", "category": "Safety",     "hsn_code": "5608"},
    {"id": _det_id("item_waterproof"),  "name": "Waterproofing Chem","code": "OTH001","unit": "ltr", "category": "Other",      "hsn_code": "3824"},
]

# Phase C: Parties (10 suppliers, 5 staff, 3 subcontractors, 1 lender = 19)
PARTIES = [
    # Suppliers
    {"id": _det_id("sup_1"),  "party_type": "supplier",      "name": "Ambuja Cement Agency",    "code": "SUP001", "phone": "9800000001", "gstin": "07AADCA0001A1ZA", "opening_balance": 50000, "opening_balance_type": "dr"},
    {"id": _det_id("sup_2"),  "party_type": "supplier",      "name": "Tata Steel Distributor",  "code": "SUP002", "phone": "9800000002", "gstin": "07AADCT0002A1ZB", "opening_balance": 10000, "opening_balance_type": "cr"},
    {"id": _det_id("sup_3"),  "party_type": "supplier",      "name": "Krishna Electricals",     "code": "SUP003", "phone": "9800000003", "gstin": "07AADCK0003A1ZC", "opening_balance": 0, "opening_balance_type": "cr"},
    {"id": _det_id("sup_4"),  "party_type": "supplier",      "name": "Gupta Plumbing House",    "code": "SUP004", "phone": "9800000004", "gstin": "07AADCG0004A1ZD", "opening_balance": 0, "opening_balance_type": "cr"},
    {"id": _det_id("sup_5"),  "party_type": "supplier",      "name": "Rajesh Sand & Aggregate", "code": "SUP005", "phone": "9800000005", "gstin": "07AADCR0005A1ZE", "opening_balance": 0, "opening_balance_type": "cr"},
    {"id": _det_id("sup_6"),  "party_type": "supplier",      "name": "Shree Paint Gallery",     "code": "SUP006", "phone": "9800000006", "gstin": "07AADCS0006A1ZF", "opening_balance": 0, "opening_balance_type": "cr"},
    {"id": _det_id("sup_7"),  "party_type": "supplier",      "name": "Modern Hardware Store",   "code": "SUP007", "phone": "9800000007", "gstin": "07AADCM0007A1ZG", "opening_balance": 0, "opening_balance_type": "cr"},
    {"id": _det_id("sup_8"),  "party_type": "supplier",      "name": "Safe Zone Suppliers",     "code": "SUP008", "phone": "9800000008", "gstin": "07AADCS0008A1ZH", "opening_balance": 0, "opening_balance_type": "cr"},
    {"id": _det_id("sup_9"),  "party_type": "supplier",      "name": "Bharat Tiles & Sanitary", "code": "SUP009", "phone": "9800000009", "gstin": "07AADCB0009A1ZI", "opening_balance": 0, "opening_balance_type": "cr"},
    {"id": _det_id("sup_10"), "party_type": "supplier",      "name": "Dinesh Formwork Rental",  "code": "SUP010", "phone": "9800000010", "gstin": "07AADCD0010A1ZJ", "opening_balance": 0, "opening_balance_type": "cr"},
    # Staff
    {"id": _det_id("stf_1"),  "party_type": "staff", "name": "Ramesh Kumar (Supervisor)", "code": "STF001", "phone": "9800100001", "opening_balance": 0, "opening_balance_type": "cr"},
    {"id": _det_id("stf_2"),  "party_type": "staff", "name": "Suresh Yadav (Foreman)",    "code": "STF002", "phone": "9800100002", "opening_balance": 0, "opening_balance_type": "cr"},
    {"id": _det_id("stf_3"),  "party_type": "staff", "name": "Manoj Singh (Store)",       "code": "STF003", "phone": "9800100003", "opening_balance": 0, "opening_balance_type": "cr"},
    {"id": _det_id("stf_4"),  "party_type": "staff", "name": "Ajay Sharma (Accountant)",  "code": "STF004", "phone": "9800100004", "opening_balance": 0, "opening_balance_type": "cr"},
    {"id": _det_id("stf_5"),  "party_type": "staff", "name": "Vijay Patel (Driver)",      "code": "STF005", "phone": "9800100005", "opening_balance": 0, "opening_balance_type": "cr"},
    # Subcontractors
    {"id": _det_id("sub_1"),  "party_type": "subcontractor", "name": "Sharma Construction Co",   "code": "SUB001", "phone": "9800200001", "opening_balance": 0, "opening_balance_type": "cr"},
    {"id": _det_id("sub_2"),  "party_type": "subcontractor", "name": "Patel Electrical Works",   "code": "SUB002", "phone": "9800200002", "opening_balance": 0, "opening_balance_type": "cr"},
    {"id": _det_id("sub_3"),  "party_type": "subcontractor", "name": "Khan Plumbing Services",   "code": "SUB003", "phone": "9800200003", "opening_balance": 0, "opening_balance_type": "cr"},
    # Lender
    {"id": _det_id("lndr_1"), "party_type": "lender",        "name": "Punjab National Bank",     "code": "LND001", "phone": "9800300001", "opening_balance": 0, "opening_balance_type": "cr"},
]

# Phase D: Supplier ↔ Item mappings (with default rates)
SUPPLIER_ITEM_MAPPINGS = [
    # SUP001 (Ambuja Cement) → Cement
    {"supplier_id": _det_id("sup_1"), "item_id": _det_id("item_cement"), "default_unit": "bag", "default_rate": 380, "gst_percent": 28},
    # SUP002 (Tata Steel) → Steel items
    {"supplier_id": _det_id("sup_2"), "item_id": _det_id("item_tmt12"), "default_unit": "kg", "default_rate": 65, "gst_percent": 18},
    {"supplier_id": _det_id("sup_2"), "item_id": _det_id("item_tmt16"), "default_unit": "kg", "default_rate": 62, "gst_percent": 18},
    {"supplier_id": _det_id("sup_2"), "item_id": _det_id("item_binding_wire"), "default_unit": "kg", "default_rate": 55, "gst_percent": 18},
    # SUP003 (Krishna Electricals) → Electrical
    {"supplier_id": _det_id("sup_3"), "item_id": _det_id("item_wire15"), "default_unit": "mtr", "default_rate": 12, "gst_percent": 18},
    {"supplier_id": _det_id("sup_3"), "item_id": _det_id("item_wire25"), "default_unit": "mtr", "default_rate": 18, "gst_percent": 18},
    {"supplier_id": _det_id("sup_3"), "item_id": _det_id("item_mcb"), "default_unit": "nos", "default_rate": 180, "gst_percent": 18},
    {"supplier_id": _det_id("sup_3"), "item_id": _det_id("item_switch"), "default_unit": "nos", "default_rate": 45, "gst_percent": 18},
    # SUP004 (Gupta Plumbing) → Plumbing
    {"supplier_id": _det_id("sup_4"), "item_id": _det_id("item_pipe_half"), "default_unit": "mtr", "default_rate": 35, "gst_percent": 18},
    {"supplier_id": _det_id("sup_4"), "item_id": _det_id("item_pipe_one"), "default_unit": "mtr", "default_rate": 55, "gst_percent": 18},
    {"supplier_id": _det_id("sup_4"), "item_id": _det_id("item_pvc_fitting"), "default_unit": "nos", "default_rate": 22, "gst_percent": 18},
    # SUP005 (Rajesh Sand) → Sand + Aggregate
    {"supplier_id": _det_id("sup_5"), "item_id": _det_id("item_sand"), "default_unit": "cum", "default_rate": 2800, "gst_percent": 5},
    {"supplier_id": _det_id("sup_5"), "item_id": _det_id("item_aggregate20"), "default_unit": "cum", "default_rate": 1800, "gst_percent": 5},
    {"supplier_id": _det_id("sup_5"), "item_id": _det_id("item_aggregate10"), "default_unit": "cum", "default_rate": 2000, "gst_percent": 5},
    {"supplier_id": _det_id("sup_5"), "item_id": _det_id("item_bricks"), "default_unit": "nos", "default_rate": 8, "gst_percent": 5},
    # SUP006 (Paint) → Paint
    {"supplier_id": _det_id("sup_6"), "item_id": _det_id("item_paint_ext"), "default_unit": "nos", "default_rate": 4500, "gst_percent": 28},
    {"supplier_id": _det_id("sup_6"), "item_id": _det_id("item_paint_int"), "default_unit": "nos", "default_rate": 3200, "gst_percent": 28},
    # SUP007 (Hardware) → Hardware
    {"supplier_id": _det_id("sup_7"), "item_id": _det_id("item_nails"), "default_unit": "kg", "default_rate": 75, "gst_percent": 18},
    # SUP008 (Safety) → Safety
    {"supplier_id": _det_id("sup_8"), "item_id": _det_id("item_helmet"), "default_unit": "nos", "default_rate": 250, "gst_percent": 18},
    {"supplier_id": _det_id("sup_8"), "item_id": _det_id("item_safety_net"), "default_unit": "sqm", "default_rate": 45, "gst_percent": 18},
    # SUP009 (Tiles) → Tiles
    {"supplier_id": _det_id("sup_9"), "item_id": _det_id("item_tile_floor"), "default_unit": "nos", "default_rate": 85, "gst_percent": 28},
    {"supplier_id": _det_id("sup_9"), "item_id": _det_id("item_tile_wall"), "default_unit": "nos", "default_rate": 55, "gst_percent": 28},
    # SUP010 (Formwork) → Formwork
    {"supplier_id": _det_id("sup_10"), "item_id": _det_id("item_plywood"), "default_unit": "nos", "default_rate": 1800, "gst_percent": 18},
    {"supplier_id": _det_id("sup_10"), "item_id": _det_id("item_shuttering"), "default_unit": "nos", "default_rate": 550, "gst_percent": 18},
]

# Phase F: Challans (5 challans, chronological dates)
BASE_DATE = datetime(2026, 1, 15, tzinfo=timezone.utc)  # Start date for golden data

def _ch_date(day_offset):
    return (BASE_DATE + timedelta(days=day_offset)).strftime("%Y-%m-%d")

CHALLANS = [
    {
        "id": _det_id("ch_1"), "challan_no": "GCH/001",
        "challan_date": _ch_date(0), "site_key": "site_a1", "party_key": "sup_1",
        "vehicle_no": "DL-01-AB-1234",
        "line_items": [
            {"item_key": "item_cement", "name": "Cement OPC 43", "unit": "bag", "quantity": 50, "rate": 380, "amount": 19000},
            {"item_key": "item_tmt12", "name": "TMT 12mm Fe500D", "unit": "kg", "quantity": 200, "rate": 65, "amount": 13000},
        ],
        "total_amount": 32000,
    },
    {
        "id": _det_id("ch_2"), "challan_no": "GCH/002",
        "challan_date": _ch_date(3), "site_key": "site_a1", "party_key": "sup_1",
        "vehicle_no": "DL-01-AB-1234",
        "line_items": [
            {"item_key": "item_cement", "name": "Cement OPC 43", "unit": "bag", "quantity": 30, "rate": 380, "amount": 11400},
        ],
        "total_amount": 11400,
    },
    {
        "id": _det_id("ch_3"), "challan_no": "GCH/003",
        "challan_date": _ch_date(5), "site_key": "site_a2", "party_key": "sup_5",
        "vehicle_no": "DL-02-CD-5678",
        "line_items": [
            {"item_key": "item_bricks", "name": "Red Bricks 9x4x3", "unit": "nos", "quantity": 1000, "rate": 8, "amount": 8000},
        ],
        "total_amount": 8000,
    },
    {
        "id": _det_id("ch_4"), "challan_no": "GCH/004",
        "challan_date": _ch_date(7), "site_key": "site_a2", "party_key": "sup_3",
        "vehicle_no": "DL-03-EF-9012",
        "line_items": [
            {"item_key": "item_wire15", "name": "Wire 1.5 sqmm", "unit": "mtr", "quantity": 300, "rate": 12, "amount": 3600},
        ],
        "total_amount": 3600,
    },
    {
        "id": _det_id("ch_5"), "challan_no": "GCH/005",
        "challan_date": _ch_date(10), "site_key": "site_a1", "party_key": "sup_4",
        "vehicle_no": "DL-04-GH-3456",
        "line_items": [
            {"item_key": "item_pipe_half", "name": "CPVC Pipe 1/2\"", "unit": "mtr", "quantity": 100, "rate": 35, "amount": 3500},
        ],
        "total_amount": 3500,
    },
]

# Phase G: Challan → Bill conversions (CH_1 and CH_3)
CONVERT_CHALLANS = ["ch_1", "ch_3"]

# Phase H: Direct bills (3 bills)
DIRECT_BILLS = [
    {
        "id": _det_id("bill_d1"), "bill_no": "GBL/D01",
        "bill_date": _ch_date(15), "bill_type": "supplier_bill",
        "site_key": "site_a1", "party_key": "sup_2",
        "line_items": [
            {"item_key": "item_tmt16", "name": "TMT 16mm Fe500D", "unit": "kg", "quantity": 300, "rate": 62, "amount": 18600},
        ],
        "subtotal": 18600, "gst_percent": 18, "gst_amount": 3348, "total_amount": 18600, "grand_total": 21948,
    },
    {
        "id": _det_id("bill_d2"), "bill_no": "GBL/D02",
        "bill_date": _ch_date(18), "bill_type": "supplier_bill",
        "site_key": "site_a2", "party_key": "sup_3",
        "line_items": [
            {"item_key": "item_wire15", "name": "Wire 1.5 sqmm", "unit": "mtr", "quantity": 500, "rate": 12, "amount": 6000},
        ],
        "subtotal": 6000, "gst_percent": 18, "gst_amount": 1080, "total_amount": 6000, "grand_total": 7080,
    },
    {
        "id": _det_id("bill_d3"), "bill_no": "GBL/D03",
        "bill_date": _ch_date(20), "bill_type": "supplier_bill",
        "site_key": "site_a1", "party_key": "sup_1",
        "line_items": [
            {"item_key": "item_cement", "name": "Cement OPC 43", "unit": "bag", "quantity": 40, "rate": 380, "amount": 15200},
        ],
        "subtotal": 15200, "gst_percent": 28, "gst_amount": 4256, "total_amount": 15200, "grand_total": 19456,
    },
]

# Phase I: Payments (4 payments)
PAYMENTS = [
    {"id": _det_id("pay_1"), "payment_no": "GPAY/001", "payment_date": _ch_date(22), "site_key": "site_a1", "party_key": "sup_1", "amount": 30000, "payment_type": "supplier_payment", "is_cash": False, "reference_no": "NEFT-001", "remarks": "Partial payment to Ambuja"},
    {"id": _det_id("pay_2"), "payment_no": "GPAY/002", "payment_date": _ch_date(25), "site_key": "site_a1", "party_key": "sup_2", "amount": 20000, "payment_type": "supplier_payment", "is_cash": True, "reference_no": None, "remarks": "Cash payment to Tata Steel"},
    {"id": _det_id("pay_3"), "payment_no": "GPAY/003", "payment_date": _ch_date(28), "site_key": "site_a2", "party_key": "sup_3", "amount": 15000, "payment_type": "supplier_payment", "is_cash": False, "reference_no": "NEFT-002", "remarks": "Payment to Krishna Electricals"},
    {"id": _det_id("pay_4"), "payment_no": "GPAY/004", "payment_date": _ch_date(30), "site_key": "site_a1", "party_key": "sup_1", "amount": 48656, "payment_type": "supplier_payment", "is_cash": False, "reference_no": "NEFT-003", "remarks": "Full settlement to Ambuja (opening 50k + bills - pay1)"},
]

# Phase K: Other Expenses (12 deterministic entries: 6 per site)
# Includes same-day entries for chronology test + one to-be-updated entry
OTHER_EXPENSES = [
    # SITE_A1 (Civil) — 6 entries
    {"id": _det_id("exp_a1_diesel"),    "expense_no": "GEXP/001", "expense_date": _ch_date(2),  "site_key": "site_a1", "category": "Diesel/Fuel",       "description": "Diesel for DG set and JCB",         "amount": 8500,  "is_cash": True,  "remarks": "Weekly fuel purchase"},
    {"id": _det_id("exp_a1_transport"), "expense_no": "GEXP/002", "expense_date": _ch_date(5),  "site_key": "site_a1", "category": "Transport",         "description": "Material transport local",          "amount": 3200,  "is_cash": True,  "remarks": "Tempo hire for cement bags"},
    {"id": _det_id("exp_a1_labour"),    "expense_no": "GEXP/003", "expense_date": _ch_date(8),  "site_key": "site_a1", "category": "Labour Misc",       "description": "Helper wages for unloading",        "amount": 2500,  "is_cash": True,  "remarks": "4 helpers x 625"},
    {"id": _det_id("exp_a1_repair"),    "expense_no": "GEXP/004", "expense_date": _ch_date(12), "site_key": "site_a1", "category": "Repair/Maintenance", "description": "Mixer machine repair",              "amount": 4200,  "is_cash": False, "remarks": "Motor winding replaced"},
    {"id": _det_id("exp_a1_office"),    "expense_no": "GEXP/005", "expense_date": _ch_date(12), "site_key": "site_a1", "category": "Site Office",       "description": "Office supplies + printing",        "amount": 1800,  "is_cash": True,  "remarks": "Same-day entry #1 (chronology test)"},
    {"id": _det_id("exp_a1_water"),     "expense_no": "GEXP/006", "expense_date": _ch_date(16), "site_key": "site_a1", "category": "Water/Supply",      "description": "Water tanker for curing",           "amount": 3000,  "is_cash": True,  "remarks": "2 tankers x 1500"},
    # SITE_A2 (Finishing) — 6 entries
    {"id": _det_id("exp_a2_elec"),      "expense_no": "GEXP/007", "expense_date": _ch_date(6),  "site_key": "site_a2", "category": "Electrical Petty",  "description": "Small electrical fittings",         "amount": 1500,  "is_cash": True,  "remarks": "Tape, connectors, clamps"},
    {"id": _det_id("exp_a2_plumb"),     "expense_no": "GEXP/008", "expense_date": _ch_date(9),  "site_key": "site_a2", "category": "Plumbing Petty",   "description": "Teflon tape, solvent, misc fittings","amount": 950,   "is_cash": True,  "remarks": "Small plumbing consumables"},
    {"id": _det_id("exp_a2_tiles_tr"),  "expense_no": "GEXP/009", "expense_date": _ch_date(12), "site_key": "site_a2", "category": "Transport",         "description": "Tiles transport from godown",       "amount": 2800,  "is_cash": True,  "remarks": "Same-day entry #2 (chronology test — same date as A1 repair+office)"},
    {"id": _det_id("exp_a2_safety"),    "expense_no": "GEXP/010", "expense_date": _ch_date(14), "site_key": "site_a2", "category": "Safety/PPE",        "description": "Safety shoes + gloves for workers", "amount": 6500,  "is_cash": False, "remarks": "10 pairs shoes + 20 gloves"},
    {"id": _det_id("exp_a2_tools"),     "expense_no": "GEXP/011", "expense_date": _ch_date(19), "site_key": "site_a2", "category": "Tools/Consumables", "description": "Drill bits, cutting discs, blades", "amount": 3800,  "is_cash": True,  "remarks": "Monthly tools replenishment"},
    {"id": _det_id("exp_a2_petty"),     "expense_no": "GEXP/012", "expense_date": _ch_date(19), "site_key": "site_a2", "category": "Misc Petty Cash",   "description": "Tea, water, miscellaneous",         "amount": 1200,  "is_cash": True,  "remarks": "Same-day entry #3 (same date as tools — update test target)"},
]

# Expected totals for verification
# SITE_A1: 8500 + 3200 + 2500 + 4200 + 1800 + 3000 = 23200
# SITE_A2: 1500 + 950 + 2800 + 6500 + 3800 + 1200 = 16750
# Total: 23200 + 16750 = 39950
EXPECTED_OTHER_EXPENSES_TOTAL_A1 = 23200
EXPECTED_OTHER_EXPENSES_TOTAL_A2 = 16750
EXPECTED_OTHER_EXPENSES_TOTAL = 39950

# Update test: after seeding, update exp_a2_petty amount from 1200 to 1500
# New SITE_A2 total after update: 16750 - 1200 + 1500 = 17050
# New total after update: 23200 + 17050 = 40250
EXPENSE_UPDATE_TARGET_ID = _det_id("exp_a2_petty")
EXPENSE_UPDATE_NEW_AMOUNT = 1500
EXPENSE_UPDATE_NEW_REMARKS = "Tea, water, miscellaneous (updated: added snacks)"
EXPECTED_OTHER_EXPENSES_TOTAL_A2_UPDATED = 17050
EXPECTED_OTHER_EXPENSES_TOTAL_UPDATED = 40250

# Phase L: Bulk items and parties for pagination stress
BULK_PARTY_COUNT = 500  # Extra parties to reach 500+
BULK_ITEM_COUNT = 2000  # Extra items to reach 2000+

# Phase M: Salary Test Data
# 5 staff, monthly payroll for Jan 2026, payments (partial + full + 0 balance)
SALARY_STAFF = [
    {"id": _det_id("staff_1"), "name": "Rajesh Kumar",   "phone": "9100000001", "designation": "Supervisor",  "salary_type": "monthly", "base_salary": 25000, "pf_enabled": True,  "esi_enabled": True,
     "site_allocations": [{"site_id": _det_id("site_a1"), "allocation_pct": 60}, {"site_id": _det_id("site_a2"), "allocation_pct": 40}]},
    {"id": _det_id("staff_2"), "name": "Mohan Singh",    "phone": "9100000002", "designation": "Mason",       "salary_type": "monthly", "base_salary": 18000, "pf_enabled": True,  "esi_enabled": False,
     "site_allocations": [{"site_id": _det_id("site_a1"), "allocation_pct": 100}]},
    {"id": _det_id("staff_3"), "name": "Suresh Yadav",   "phone": "9100000003", "designation": "Helper",      "salary_type": "daily",   "base_salary": 600,   "pf_enabled": False, "esi_enabled": False,
     "site_allocations": [{"site_id": _det_id("site_a2"), "allocation_pct": 100}]},
    {"id": _det_id("staff_4"), "name": "Priya Sharma",   "phone": "9100000004", "designation": "Accountant",  "salary_type": "monthly", "base_salary": 22000, "pf_enabled": True,  "esi_enabled": True,
     "site_allocations": [{"site_id": _det_id("site_a1"), "allocation_pct": 50}, {"site_id": _det_id("site_a2"), "allocation_pct": 50}]},
    {"id": _det_id("staff_5"), "name": "Amit Patel",     "phone": "9100000005", "designation": "Electrician", "salary_type": "monthly", "base_salary": 20000, "pf_enabled": False, "esi_enabled": False,
     "site_allocations": [{"site_id": _det_id("site_a2"), "allocation_pct": 100}]},
]
SALARY_MONTHS = ["2026-01"]  # month for payroll run
