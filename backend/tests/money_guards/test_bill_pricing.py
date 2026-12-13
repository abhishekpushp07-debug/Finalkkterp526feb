"""Money guard: bill / challan pricing (discount, GST % on material after discount, GST per charge, line tax, paise half-up).
Hand-worked rupee examples and an exact-fraction oracle of the owner's rule, against all three places that work it out today:
the website screen (billPricing.js, run unchanged by node), the phone pipeline (owner_app/forms_goods.price) and the server
save check (transaction_validation.validate_invoice). Pure: no database, no server, nothing written."""
import importlib
import importlib.util
import json
import os
import random
import subprocess
import sys
from fractions import Fraction
from math import floor
from pathlib import Path

import pytest
from fastapi import HTTPException

sys.path.insert(0, "/app/backend")
HERE = Path(__file__).parent
CHARGES = ("transport", "labour", "other")
KEYS = ("subtotal", "line_tax", "discount", "charges", "gst", "grand")
JS_KEYS = dict(zip(KEYS, ("subtotal", "lineTax", "discountAmt", "charges", "gstAmt", "grandTotal")))


def line(q, r, tax=None):
    return {"quantity": q, "rate": r, **({"tax_percent": tax} if tax is not None else {})}


def form(lines, gst=0, dtype="flat", dval=0, **charges):
    return {"line_items": lines, "gst_percent": gst, "discount_type": dtype, "discount_value": dval,
            **{f"{c}_charge": charges.get(c, 0) for c in CHARGES}, **{f"{c}_gst_percent": charges.get(f"{c}_gst", 0) for c in CHARGES}}


# (what it shows, form, subtotal, line tax, discount, charges, GST, grand total) — every figure worked out by hand
HAND = [
    ("10 bags x Rs 400, GST 18%", form([line(10, 400)], 18), "4000", "0", "0", "0", "720", "4720"),
    ("2.5 x Rs 333.33 = 833.325 -> 833.33, GST 5% = 41.6665 -> 41.67", form([line(2.5, 333.33)], 5), "833.33", "0", "0", "0", "41.67", "875.00"),
    ("flat Rs 100 off Rs 4,000, GST 12% on Rs 3,900", form([line(10, 400)], 12, "flat", 100), "4000", "0", "100", "0", "468", "4368"),
    ("7.5% off Rs 1,234.56 = 92.592 -> 92.59, GST 18% on 1,141.97", form([line(1, 1234.56)], 18, "percent", 7.5), "1234.56", "0", "92.59", "0", "205.55", "1347.52"),
    ("transport 500 at 18% + labour 250 no GST, material 1,250 at 5%", form([line(100, 12.5)], 5, transport=500, transport_gst=18, labour=250),
     "1250", "0", "0", "750", "152.50", "2152.50"),
    ("Rs 0.005 -> Rs 0.01 (half-up)", form([line(1, 0.005)]), "0.01", "0", "0", "0", "0", "0.01"),
    ("Rs 2.345 -> Rs 2.35 (half-up)", form([line(1, 2.345)]), "2.35", "0", "0", "0", "0", "2.35"),
    ("3 x Rs 99.99 at GST 28% = 83.9916 -> 83.99", form([line(3, 99.99)], 28), "299.97", "0", "0", "0", "83.99", "383.96"),
    ("bill line tax 18% on Rs 1,000", form([line(4, 250, 18)]), "1000", "180", "0", "0", "0", "1180"),
    ("999.999 -> 1,000.00 and 99.995 -> 100.00, 10% off, GST 18% on 990", form([line(3, 333.333), line(7, 14.285)], 18, "percent", 10),
     "1100", "0", "110", "0", "178.20", "1168.20"),
    ("each charge its own GST %: 12 + 1.6665 + 8.0004 + 2.8028 = 24.4697 -> 24.47",
     form([line(1, 100)], 12, transport=33.33, transport_gst=5, labour=66.67, labour_gst=12, other=10.01, other_gst=28), "100", "0", "0", "110.01", "24.47", "234.48"),
    ("discount = the whole amount: no GST left", form([line(1, 500)], 18, "flat", 500), "500", "0", "500", "0", "0", "0"),
    ("3.333% off Rs 999.99 = 33.3297 -> 33.33, GST 5% on 966.66 = 48.333 -> 48.33", form([line(1, 999.99)], 5, "percent", 3.333),
     "999.99", "0", "33.33", "0", "48.33", "1014.99"),
    ("emptied boxes count as 0", {**form([line("", "")]), "discount_value": "", "gst_percent": "", "transport_charge": ""}, "0", "0", "0", "0", "0", "0"),
    ("Rs 10.10 at GST 5% = 0.505 -> 0.51", form([line(1, 10.1)], 5), "10.10", "0", "0", "0", "0.51", "10.61"),
    ("no lines, transport 1,200 at GST 5%", form([], 0, transport=1200, transport_gst=5), "0", "0", "0", "1200", "60", "1260"),
    ("100% off: nothing to pay", form([line(2, 50)], 18, "percent", 100), "100", "0", "100", "0", "0", "0"),
    ("3 x 12.345 = 37.035 -> 37.04, line tax 12% = 4.4448 -> 4.44", form([line(3, 12.345, 12)]), "37.04", "4.44", "0", "0", "0", "41.48"),
]


def r2(x: Fraction) -> Fraction:
    """To the paisa, half-up (an exact half goes away from zero), like ROUND_HALF_UP."""
    n = floor(abs(x) * 100 + Fraction(1, 2))
    return Fraction(n if x >= 0 else -n, 100)


def fr(x: object) -> Fraction:
    return Fraction(str(x)) if x not in (None, "") else Fraction(0)


def oracle(f: dict) -> dict[str, Fraction]:
    """The owner's rule, in exact fractions (a different way of counting from the three places under test)."""
    amounts = [r2(fr(ln.get("quantity")) * fr(ln.get("rate"))) for ln in f["line_items"]]
    tax = sum((r2(a * fr(ln.get("tax_percent")) / 100) for a, ln in zip(amounts, f["line_items"])), Fraction(0))
    subtotal, d = sum(amounts, Fraction(0)), fr(f.get("discount_value"))
    discount = r2(subtotal * d / 100 if f.get("discount_type") == "percent" else d)
    charges = [r2(fr(f.get(f"{c}_charge"))) for c in CHARGES]
    on_charges = sum((ch * fr(f.get(f"{c}_gst_percent")) / 100 for ch, c in zip(charges, CHARGES)), Fraction(0))
    gst = r2((subtotal - discount) * fr(f.get("gst_percent")) / 100 + on_charges)
    return {"subtotal": subtotal, "line_tax": tax, "discount": discount, "charges": sum(charges, Fraction(0)), "gst": gst,
            "grand": subtotal - discount + sum(charges, Fraction(0)) + gst + tax}


def made(seed: int) -> dict:
    """A random but realistic bill: up to 4 lines, quantities to 3 places, rates to 2-3 places, any GST slab, either discount, charges."""
    rnd = random.Random(seed)
    num = lambda most, places: round(rnd.uniform(0, most), places)  # noqa: E731
    lines = [line(num(500, rnd.choice((0, 1, 2, 3))), num(5000, rnd.choice((2, 3))), rnd.choice((None, 0, 5, 12, 18, 28))) for _ in range(rnd.randint(0, 4))]
    pct = rnd.random() < 0.5
    charges = {c: (num(3000, 2) if rnd.random() < 0.5 else 0) for c in CHARGES}
    return form(lines, rnd.choice((0, 5, 12, 18, 28)), "percent" if pct else "flat", num(30, 3) if pct else num(800, 2),
                **charges, **{f"{c}_gst": rnd.choice((0, 0, 5, 12, 18, 28)) for c in CHARGES})


MADE = [made(seed) for seed in range(300)]


def planted(env: str, name: str):
    """The real module; only the planted-mistake proof (plant_money_mistakes.py) names a changed copy through an env var."""
    path = os.environ.get(env)
    if not path:
        return importlib.import_module(name)
    spec = importlib.util.spec_from_file_location(f"{name}_planted", path)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = name.rpartition(".")[0]
    spec.loader.exec_module(mod)
    return mod


def website(forms: list[dict]) -> list[dict]:
    js = os.environ.get("BILL_PRICING_JS", "")
    out = subprocess.run(["node", str(HERE / "bill_pricing_js.cjs"), *([js] if js else [])], input=json.dumps(forms), capture_output=True, text=True, timeout=120, check=True)
    return [{k: fr(row[JS_KEYS[k]]) for k in KEYS} for row in json.loads(out.stdout)]


def phone(f: dict) -> dict[str, Fraction]:
    p = planted("FORMS_GOODS_PY", "owner_app.forms_goods").price(f, f["line_items"])
    return {k: fr(p[k]) for k in KEYS}


@pytest.fixture(scope="module")
def screen() -> dict[str, list[dict]]:
    return {"hand": website([h[1] for h in HAND]), "made": website(MADE)}


def expected(h: tuple) -> dict[str, Fraction]:
    return dict(zip(KEYS, map(Fraction, h[2:])))


@pytest.mark.parametrize("h", HAND, ids=[h[0][:40] for h in HAND])
def test_hand_examples_oracle(h):
    assert oracle(h[1]) == expected(h)


@pytest.mark.parametrize("i", range(len(HAND)), ids=[h[0][:40] for h in HAND])
def test_hand_examples_website_screen(screen, i):
    assert screen["hand"][i] == expected(HAND[i])


@pytest.mark.parametrize("h", HAND, ids=[h[0][:40] for h in HAND])
def test_hand_examples_phone_pipeline(h):
    assert phone(h[1]) == expected(h)


def test_300_made_bills_website_screen(screen):
    wrong = [(i, MADE[i], got, oracle(MADE[i])) for i, got in enumerate(screen["made"]) if got != oracle(MADE[i])]
    assert not wrong, wrong[:2]


def test_300_made_bills_phone_pipeline():
    wrong = [(i, MADE[i]) for i, f in enumerate(MADE) if phone(f) != oracle(f)]
    assert not wrong, wrong[:2]


def request_of(f: dict, want: dict[str, Fraction]):
    """The save request the screen sends: every box plus the amounts it worked out."""
    from routers.transactions import BillRequest, ChallanRequest
    taxed = any("tax_percent" in ln for ln in f["line_items"])
    body = {**{k: v for k, v in f.items() if k != "line_items"}, "discount_amount": float(want["discount"]), "gst_amount": float(want["gst"]),
            "grand_total": float(want["grand"]), "line_items": [{"item_name": "Cement", **ln} for ln in f["line_items"]]}
    if taxed:
        return BillRequest(bill_date="2026-12-01", bill_type="labour_bill", site_id="s", party_id="p", party_type="labour_contractor", **body), True
    return ChallanRequest(challan_date="2026-12-01", site_id="s", **body), False


SAVED = [h for h in HAND if "emptied" not in h[0]]


@pytest.mark.parametrize("h", SAVED, ids=[h[0][:40] for h in SAVED])
def test_server_accepts_the_right_parts(h):
    request, is_bill = request_of(h[1], expected(h))
    planted("TRANSACTION_VALIDATION_PY", "transaction_validation").validate_invoice(request, is_bill=is_bill)
    assert fr(request.grand_total) == expected(h)["grand"]


@pytest.mark.parametrize("change, words", [({"grand": Fraction(1, 100)}, "Grand total mismatch"), ({"discount": Fraction(1, 100), "grand": -Fraction(1, 100)}, None)])
def test_server_refuses_parts_that_do_not_add_up(change, words):
    want = expected(HAND[2])
    request, is_bill = request_of(HAND[2][1], {k: v + change.get(k, 0) for k, v in want.items()})
    if words is None:   # discount 0.01 more and total 0.01 less: still adds up, so the server takes it (it does not work the discount out)
        planted("TRANSACTION_VALIDATION_PY", "transaction_validation").validate_invoice(request, is_bill=is_bill)
        return
    with pytest.raises(HTTPException) as no:
        planted("TRANSACTION_VALIDATION_PY", "transaction_validation").validate_invoice(request, is_bill=is_bill)
    assert no.value.status_code == 400 and words in no.value.detail


def test_server_refuses_discount_above_subtotal():
    request, is_bill = request_of(form([line(1, 500)], 0, "flat", 500.01), {"discount": Fraction("500.01"), "gst": Fraction(0), "grand": Fraction(0)})
    with pytest.raises(HTTPException) as no:
        planted("TRANSACTION_VALIDATION_PY", "transaction_validation").validate_invoice(request, is_bill=is_bill)
    assert no.value.status_code == 400 and "discount_amount cannot exceed subtotal" in no.value.detail


def test_server_refuses_a_line_amount_that_is_not_quantity_x_rate():
    request, is_bill = request_of(form([line(10, 400)], 18), expected(HAND[0]))
    request.line_items[0].amount = 3999.99
    request.line_items[0].model_fields_set.add("amount")
    with pytest.raises(HTTPException) as no:
        planted("TRANSACTION_VALIDATION_PY", "transaction_validation").validate_invoice(request, is_bill=is_bill)
    assert no.value.status_code == 400 and "amount must equal quantity" in no.value.detail


def test_today_server_takes_the_gst_amount_as_sent():
    """Owner list (not a business change): today the server does not work GST out from GST %; a 'GST 18%' challan with Rs 0 GST is saved.
    Pinned so that any change to this rule is seen."""
    request, is_bill = request_of(form([line(10, 400)], 18), {"discount": Fraction(0), "gst": Fraction(0), "grand": Fraction(4000)})
    planted("TRANSACTION_VALIDATION_PY", "transaction_validation").validate_invoice(request, is_bill=is_bill)
    assert request.gst_amount == 0 and request.grand_total == 4000
