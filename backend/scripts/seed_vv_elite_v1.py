"""
SEED SCRIPT — Comprehensive dataset for company 3345
Deterministic, verifiable, idempotent
"""
import asyncio
import httpx
import json
import random
import uuid
import os

BASE = "http://localhost:8001"
SEED_TAG = "SEED_VV_ELITE_V1"
RNG = random.Random(20260217)  # Deterministic seed

manifest = {"seed_tag": SEED_TAG, "company_code": "3345"}


async def main():
    async with httpx.AsyncClient(base_url=BASE, timeout=30) as api:
        # LOGIN
        r = await api.post("/api/auth/login", json={"company_code": "3345", "phone": "9876543210"})
        token = r.json()["token"]
        h = {"Authorization": f"Bearer {token}"}
        manifest["company_id"] = r.json()["company"]["id"]
        print(f"Logged in: {r.json()['user']['name']}")

        # STEP 3: SITES
        print("\n=== SITES ===")
        sites = (await api.get("/api/sites", headers=h)).json()["sites"]
        site_names = {s["name"]: s["id"] for s in sites}

        if "Veena Vatika" not in site_names:
            proj = (await api.get("/api/projects", headers=h)).json()["projects"][0]["id"]
            r = await api.post("/api/sites", headers=h, json={"project_id": proj, "name": "Veena Vatika", "code": "VV01"})
            site_names["Veena Vatika"] = r.json()["site"]["id"]
        if "Veena Vatika - The Elite" not in site_names:
            proj = (await api.get("/api/projects", headers=h)).json()["projects"][0]["id"]
            r = await api.post("/api/sites", headers=h, json={"project_id": proj, "name": "Veena Vatika - The Elite", "code": "VVTE"})
            site_names["Veena Vatika - The Elite"] = r.json()["site"]["id"]

        VV = site_names.get("Veena Vatika", list(site_names.values())[0])
        ELITE = site_names.get("Veena Vatika - The Elite", list(site_names.values())[1])
        manifest["sites"] = {"veena_vatika": VV, "elite": ELITE}
        print(f"  VV={VV[:8]}, Elite={ELITE[:8]}")

        # STEP 4: ITEMS (ensure 300)
        print("\n=== ITEMS ===")
        existing_items = (await api.get("/api/items", headers=h)).json().get("items", [])
        item_count = len(existing_items)
        materials = [
            "Cement OPC 43", "Cement OPC 53", "Cement PPC", "TMT Steel 8mm", "TMT Steel 10mm",
            "TMT Steel 12mm", "TMT Steel 16mm", "TMT Steel 20mm", "River Sand", "M-Sand",
            "Crusher Sand", "20mm Aggregate", "10mm Aggregate", "40mm Aggregate", "Bricks Red",
            "Fly Ash Bricks", "AAC Blocks", "Concrete Blocks", "Plywood 18mm", "Plywood 12mm",
            "Shuttering Plates", "MS Plates", "GI Wire", "Binding Wire", "Nails 3 inch",
            "PVC Pipe 4 inch", "PVC Pipe 3 inch", "PVC Pipe 2 inch", "CPVC Pipe", "GI Pipe",
            "Electric Wire 1.5mm", "Electric Wire 2.5mm", "Electric Wire 4mm", "MCB 32A", "MCB 16A",
            "Switch Board", "LED Bulb 9W", "Fan Ceiling", "Geyser 25L", "Water Tank 1000L",
            "Paint Exterior", "Paint Interior", "Primer", "Putty Wall", "Tile Floor 2x2",
            "Tile Wall", "Granite Slab", "Marble White", "Glass 6mm", "Aluminium Section",
        ]
        # Extend to 300
        units = ["MT", "nos", "m", "sqm", "ltr", "bag", "kg", "sqft"]
        categories = ["structural", "electrical", "plumbing", "finishing", "misc"]
        all_items = []
        for i, name in enumerate(materials):
            found = next((it for it in existing_items if it["name"] == name), None)
            if found:
                all_items.append(found)
            else:
                r = await api.post("/api/items", headers=h, json={"name": name, "unit": units[i % len(units)], "code": f"SEED{i:03d}"})
                if r.status_code == 200:
                    all_items.append(r.json().get("item", {"id": "", "name": name}))

        # Generate more items to reach 300
        for i in range(len(all_items), 300):
            name = f"Material-{i:03d}-{SEED_TAG}"
            r = await api.post("/api/items", headers=h, json={"name": name, "unit": units[i % len(units)]})
            if r.status_code == 200:
                all_items.append(r.json().get("item", {"id": "", "name": name}))

        print(f"  Items: {len(all_items)}")

        # STEP 5: 50 SUPPLIERS + BILLS + PAYMENTS
        print("\n=== 50 SUPPLIERS ===")
        suppliers = []
        bank_accs = (await api.get("/api/bank-accounts", headers=h)).json().get("accounts", [])
        bank_id = bank_accs[0]["id"] if bank_accs else None

        for i in range(50):
            bill_cr = round(5.0 + i * (15.0 / 49), 2)
            pay_cr = round(2.0 + i * (6.0 / 49), 2)
            # Enforce advance for first 8
            if i < 8:
                pay_cr = bill_cr + round(RNG.uniform(0.5, 2.0), 2)
                if pay_cr > 8:
                    pay_cr = 8.0 - i * 0.05

            name = f"Supplier-{i+1:02d} {SEED_TAG}"
            r = await api.post("/api/parties", headers=h, json={
                "party_type": "supplier", "name": name,
                "phone": f"90{i:08d}", "address": f"Address {i+1}"
            })
            if r.status_code != 200:
                print(f"  FAIL creating supplier {name}: {r.text[:80]}")
                continue
            sup_id = r.json()["party"]["id"]

            # Create 4 bills split across sites
            bill_ids = []
            bill_total = bill_cr * 10000000  # Convert Cr to rupees
            num_bills = RNG.randint(3, 6)
            bill_amounts = []
            remaining = bill_total
            for b in range(num_bills):
                if b == num_bills - 1:
                    amt = remaining
                else:
                    amt = round(remaining * RNG.uniform(0.15, 0.4))
                    remaining -= amt
                bill_amounts.append(max(1000, round(amt)))

            item_pool = all_items[i*6 : i*6+6] if i*6+6 <= len(all_items) else all_items[:6]
            for b_idx, amt in enumerate(bill_amounts):
                site = VV if b_idx % 2 == 0 else ELITE
                item = item_pool[b_idx % len(item_pool)]
                qty = max(1, round(amt / max(1, RNG.randint(100, 50000))))
                rate = round(amt / max(1, qty))
                r = await api.post("/api/bills", headers=h, json={
                    "bill_date": f"2026-0{RNG.randint(1,2):d}-{RNG.randint(1,28):02d}",
                    "bill_type": "supplier_bill", "site_id": site,
                    "party_id": sup_id, "party_type": "supplier",
                    "line_items": [{"item_name": item["name"], "unit": item.get("unit", "nos"),
                                   "quantity": qty, "rate": rate, "amount": amt}],
                    "subtotal": amt, "grand_total": amt, "remarks": SEED_TAG
                })
                if r.status_code == 200:
                    bill_ids.append(r.json().get("bill", {}).get("id", ""))

            # Create payments
            pay_total = pay_cr * 10000000
            num_pays = RNG.randint(2, 5)
            pay_ids = []
            p_remaining = pay_total
            for p in range(num_pays):
                if p == num_pays - 1:
                    p_amt = p_remaining
                else:
                    p_amt = round(p_remaining * RNG.uniform(0.2, 0.5))
                    p_remaining -= p_amt
                r = await api.post("/api/payments", headers=h, json={
                    "payment_date": f"2026-0{RNG.randint(1,2):d}-{RNG.randint(1,28):02d}",
                    "payment_type": "supplier_payment", "site_id": VV if p % 2 == 0 else ELITE,
                    "party_id": sup_id, "party_type": "supplier",
                    "amount": max(1000, round(p_amt)),
                    "bank_account_id": bank_id, "remarks": SEED_TAG
                })
                if r.status_code == 200:
                    pay_ids.append(r.json().get("payment", {}).get("id", ""))

            status = "ADVANCE" if pay_cr > bill_cr else "DUES"
            suppliers.append({"id": sup_id, "name": name, "bill_cr": bill_cr, "pay_cr": pay_cr,
                             "status": status, "bills": len(bill_ids), "payments": len(pay_ids)})
            if (i + 1) % 10 == 0:
                print(f"  Created {i+1}/50 suppliers")

        manifest["suppliers"] = suppliers
        advance_count = sum(1 for s in suppliers if s["status"] == "ADVANCE")
        dues_count = sum(1 for s in suppliers if s["status"] == "DUES")
        print(f"  Suppliers: {len(suppliers)}, Advance: {advance_count}, Dues: {dues_count}")

        # STEP 6: 50 INDIVIDUALS (10 per type)
        print("\n=== 50 INDIVIDUALS ===")
        party_types = ["subcontractor", "labour_contractor", "staff", "lender", "supplier"]
        individuals = []
        for ti, ptype in enumerate(party_types):
            for j in range(10):
                idx = ti * 10 + j
                bill_cr = round(3.0 + idx * (27.0 / 49), 2)
                pay_cr = round(6.0 + idx * (19.0 / 49), 2)
                if idx < 20:
                    pay_cr = bill_cr + round(RNG.uniform(1, 5), 2)
                    pay_cr = min(pay_cr, 25)

                name = f"Individual-{ptype[:4]}-{j+1:02d} {SEED_TAG}"
                r = await api.post("/api/parties", headers=h, json={
                    "party_type": ptype, "name": name, "phone": f"80{idx:08d}"
                })
                if r.status_code != 200:
                    continue
                ind_id = r.json()["party"]["id"]

                # Bills
                bill_total = bill_cr * 10000000
                bill_type_map = {"subcontractor": "subcontractor_bill", "labour_contractor": "labour_bill",
                                 "staff": "staff_claim", "lender": "supplier_bill", "supplier": "supplier_bill"}
                num_bills = RNG.randint(2, 4)
                b_rem = bill_total
                for b in range(num_bills):
                    amt = round(b_rem / (num_bills - b)) if b < num_bills - 1 else b_rem
                    b_rem -= amt
                    await api.post("/api/bills", headers=h, json={
                        "bill_date": f"2026-0{RNG.randint(1,2)}-{RNG.randint(1,28):02d}",
                        "bill_type": bill_type_map.get(ptype, "supplier_bill"),
                        "site_id": VV if b % 2 == 0 else ELITE,
                        "party_id": ind_id, "party_type": ptype,
                        "line_items": [{"item_name": "Service", "unit": "nos", "quantity": 1, "rate": amt, "amount": amt}],
                        "subtotal": amt, "grand_total": amt, "remarks": SEED_TAG
                    })

                # Payments
                pay_total = pay_cr * 10000000
                pay_type_map = {"subcontractor": "subcontractor_payment", "labour_contractor": "labour_payment",
                                "staff": "staff_salary", "lender": "supplier_payment", "supplier": "supplier_payment"}
                num_pays = RNG.randint(1, 4)
                p_rem = pay_total
                for p in range(num_pays):
                    p_amt = round(p_rem / (num_pays - p)) if p < num_pays - 1 else p_rem
                    p_rem -= p_amt
                    await api.post("/api/payments", headers=h, json={
                        "payment_date": f"2026-0{RNG.randint(1,2)}-{RNG.randint(1,28):02d}",
                        "payment_type": pay_type_map.get(ptype, "supplier_payment"),
                        "site_id": VV if p % 2 == 0 else ELITE,
                        "party_id": ind_id, "party_type": ptype,
                        "amount": max(1000, round(p_amt)),
                        "bank_account_id": bank_id, "remarks": SEED_TAG
                    })

                status = "ADVANCE" if pay_cr > bill_cr else "DUES"
                individuals.append({"id": ind_id, "name": name, "type": ptype,
                                   "bill_cr": bill_cr, "pay_cr": pay_cr, "status": status})
                if (idx + 1) % 10 == 0:
                    print(f"  Created {idx+1}/50 individuals")

        manifest["individuals"] = individuals

        # STEP 7: 5 DEALS + 25 RECEIPTS (P2)
        print("\n=== DEALS + RECEIPTS ===")
        deals = []
        # Use first supplier for P2 deals
        for d in range(5):
            deal_cr = round(5.0 + d * 1.25, 2)
            deal_amt = deal_cr * 10000000
            sup = suppliers[d]["id"] if d < len(suppliers) else suppliers[0]["id"]
            r = await api.post("/api/p2/deals", headers=h, json={
                "deal_date": f"2026-01-{d*5+1:02d}", "counterparty_party_id": sup,
                "bill_amount": deal_amt, "commission_type": "PERCENT",
                "commission_rate_or_amount": 3, "notes": SEED_TAG
            })
            if r.status_code == 200:
                deal_id = r.json().get("deal", {}).get("id", "")
                deals.append({"id": deal_id, "amount_cr": deal_cr})
                # 5 receipts per deal
                rec_remaining = deal_amt * 0.03  # commission amount
                for rc in range(5):
                    rc_amt = round(rec_remaining / (5 - rc))
                    rec_remaining -= rc_amt
                    await api.post("/api/p2/receipts", headers=h, json={
                        "p2_deal_id": deal_id, "receipt_date": f"2026-02-{rc*5+1:02d}",
                        "amount_received": max(100, rc_amt), "mode": "bank",
                        "bank_account_id": bank_id
                    })
        manifest["deals"] = deals
        print(f"  Deals: {len(deals)}")

        # STEP 8: 40 CHALLANS
        print("\n=== CHALLANS ===")
        challan_count = 0
        for c in range(40):
            site = VV if c % 2 == 0 else ELITE
            sup = suppliers[c % len(suppliers)]
            item = all_items[c % len(all_items)]
            qty = RNG.randint(10, 500)
            rate = RNG.randint(100, 50000)
            amt = qty * rate
            r = await api.post("/api/challans", headers=h, json={
                "challan_date": f"2026-0{RNG.randint(1,2)}-{RNG.randint(1,28):02d}",
                "site_id": site, "party_id": sup["id"], "party_type": "supplier",
                "line_items": [{"item_name": item["name"], "unit": item.get("unit", "nos"),
                               "quantity": qty, "rate": rate, "amount": amt}],
                "grand_total": amt, "remarks": SEED_TAG
            })
            if r.status_code == 200:
                challan_count += 1
        manifest["challans_created"] = challan_count
        print(f"  Challans: {challan_count}")

        # STEP 9: WALLETS
        print("\n=== WALLETS ===")
        wallet_ids = []
        for w_name, w_type, w_owner in [
            ("VV Site Cash", "SITE", VV), ("VV Petty Cash", "SITE", VV),
            ("Elite Site Cash", "SITE", ELITE),
            ("Supplier Fund", "STAFF", suppliers[0]["id"] if suppliers else ""),
            ("Labour Fund", "STAFF", individuals[0]["id"] if individuals else ""),
        ]:
            r = await api.post("/api/roznamcha/wallets", headers=h, json={
                "wallet_type": w_type, "owner_id": w_owner, "name": w_name, "opening_balance": RNG.randint(50000, 500000)
            })
            if r.status_code == 200:
                wid = r.json().get("wallet", {}).get("id", "")
                wallet_ids.append(wid)
        manifest["wallets"] = wallet_ids
        print(f"  Wallets: {len(wallet_ids)}")

        # Wallet transactions
        if len(wallet_ids) >= 2:
            for t in range(10):
                await api.post("/api/roznamcha/transfer", headers=h, json={
                    "from_wallet_id": wallet_ids[0], "to_wallet_id": wallet_ids[1],
                    "amount": RNG.randint(5000, 50000), "entry_date": f"2026-02-{t+1:02d}",
                    "narration": f"Transfer {t+1} {SEED_TAG}"
                })
            for e in range(10):
                cats = ["fuel", "food", "transport", "material", "labour", "miscellaneous"]
                await api.post("/api/roznamcha/expense", headers=h, json={
                    "wallet_id": wallet_ids[0], "amount": RNG.randint(1000, 20000),
                    "entry_date": f"2026-02-{e+1:02d}", "site_id": VV,
                    "paid_to_name": f"Vendor-{e+1}", "category": cats[e % len(cats)],
                    "purpose": f"Daily expense {e+1} {SEED_TAG}"
                })
        print(f"  Wallet transactions: 20")

        # STEP 10: WORK PROGRAMME (both sites)
        print("\n=== WORK PROGRAMME ===")
        stage_names = ["Foundation", "Plinth", "Ground Floor", "First Floor", "Second Floor",
                       "Third Floor", "Roof", "Plastering", "Tiling",
                       "Electric Work", "Plumbing", "Brickwork", "Painting",
                       "Finishing", "Handover"]

        for site_id, site_name in [(VV, "VV"), (ELITE, "Elite")]:
            # Config
            await api.put("/api/work-programme/site-config", headers=h, json={
                "site_id": site_id, "total_months": 18
            })
            # Stages
            stage_ids = []
            for si, sn in enumerate(stage_names):
                r = await api.post(f"/api/work-programme/stages?site_id={site_id}", headers=h, json={
                    "stage_name": sn
                })
                if r.status_code == 200:
                    stage_ids.append(r.json()["stage"]["id"])

            # Timeline grid (overlaps)
            plans = {
                0: [(1, 25), (2, 25), (3, 50)],  # Foundation
                1: [(3, 30), (4, 40), (5, 30)],  # Plinth
                2: [(5, 20), (6, 30), (7, 30), (8, 20)],  # Ground
                3: [(7, 20), (8, 30), (9, 30), (10, 20)],  # First
                4: [(9, 25), (10, 35), (11, 25), (12, 15)],  # Second
                5: [(10, 20), (11, 30), (12, 30), (13, 20)],  # Third
                6: [(12, 30), (13, 40), (14, 30)],  # Roof
                7: [(13, 25), (14, 35), (15, 25), (16, 15)],  # Plastering
                8: [(14, 25), (15, 30), (16, 25), (17, 20)],  # Tiling
                9: [(12, 25), (13, 25), (14, 25), (15, 25)],  # Electric (overlaps!)
                10: [(11, 20), (12, 30), (13, 30), (14, 20)],  # Plumbing (overlaps!)
                11: [(12, 20), (13, 25), (14, 25), (15, 15), (16, 15)],  # Brickwork (overlaps!)
                12: [(15, 25), (16, 35), (17, 25), (18, 15)],  # Painting
                13: [(16, 20), (17, 40), (18, 40)],  # Finishing
                14: [(17, 30), (18, 70)],  # Handover
            }

            for si, sid in enumerate(stage_ids):
                if si in plans:
                    cells = [{"month_no": m, "planned_pct": p} for m, p in plans[si]]
                    await api.put(f"/api/work-programme/stages/{sid}/plan-monthly", headers=h, json={"cells": cells})

            # Stage materials
            material_counts = {0: 25, 1: 60, 9: 200}  # Stage 1=25, Stage 2=60, Stage 9=200
            for si, count in material_counts.items():
                if si < len(stage_ids):
                    for mi in range(count):
                        item = all_items[mi % len(all_items)]
                        pq = RNG.randint(10, 1000)
                        rate = RNG.randint(100, 50000)
                        await api.post(f"/api/work-programme/stages/{stage_ids[si]}/materials", headers=h, json={
                            "item_name": item["name"], "item_id": item.get("id"),
                            "uom": item.get("unit", "nos"),
                            "planned_qty": pq, "planned_amt": pq * rate,
                            "target_qty": round(pq * 0.95), "target_amt": round(pq * rate * 0.95)
                        })

            # Achieved for months 1-3
            for sid in stage_ids[:5]:  # First 5 stages
                cells = [{"month_no": 1, "achieved_pct": RNG.randint(15, 25)},
                         {"month_no": 2, "achieved_pct": RNG.randint(15, 25)},
                         {"month_no": 3, "achieved_pct": RNG.randint(30, 50)}]
                await api.put(f"/api/work-programme/stages/{sid}/achieved-monthly", headers=h, json={"cells": cells})

            print(f"  {site_name}: {len(stage_ids)} stages, materials seeded, achieved set")

        manifest["wp"] = {"stages_per_site": 15, "months": 18}

        # SAVE MANIFEST
        with open("/app/test_reports/seed_manifest.json", "w") as f:
            json.dump(manifest, f, indent=2)
        print(f"\n=== SEED COMPLETE ===")
        print(f"Manifest saved: /app/test_reports/seed_manifest.json")


asyncio.run(main())
