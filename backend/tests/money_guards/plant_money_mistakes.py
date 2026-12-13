"""Planted-mistake proof for the money guards: each mistake is planted in a throwaway copy (never in the real file) and the guards
(tests/money_guards) must turn red; with no mistake they must be green. python tests/money_guards/plant_money_mistakes.py (from /app/backend;
the stock guard needs sh /app/scripts/scratch_mongo.sh)."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

JS, PY, SERVER = "/app/frontend/src/components/ledger/billPricing.js", "/app/backend/owner_app/forms_goods.py", "/app/backend/transaction_validation.py"
STOCK = "/app/backend/stock_service.py"
ENV = {JS: "BILL_PRICING_JS", PY: "FORMS_GOODS_PY", SERVER: "TRANSACTION_VALIDATION_PY", STOCK: "STOCK_SERVICE_PY"}
MISTAKES = [
    ("screen: GST on material before the discount", JS, "subtotal.minus(discountAmt).times(decimal(form.gst_percent))", "subtotal.times(decimal(form.gst_percent))"),
    ("screen: paise rounded half-even", JS, "toDecimalPlaces(2, Decimal.ROUND_HALF_UP)", "toDecimalPlaces(2, Decimal.ROUND_HALF_EVEN)"),
    ("screen: a charge taxed at the bill's GST %", JS, "times(decimal(form[`${key}_gst_percent`]))", "times(decimal(form.gst_percent))"),
    ("screen: flat discount forgotten", JS, ": decimal(form.discount_value));", ": decimal(0));"),
    ("screen: line tax left out of the total", JS, ".plus(gstAmt).plus(lineTax)", ".plus(gstAmt)"),
    ("phone: GST on material before the discount", PY, '(subtotal - discount) * dec(v.get("gst_percent"))', 'subtotal * dec(v.get("gst_percent"))'),
    ("phone: paise rounded half-even", PY, 'quantize(Decimal("0.01"), ROUND_HALF_UP)', 'quantize(Decimal("0.01"), "ROUND_HALF_EVEN")'),
    ("phone: a charge taxed at the bill's GST %", PY, 'dec(v.get(f"{c}_gst_percent"))', 'dec(v.get("gst_percent"))'),
    ("phone: line tax left out of the total", PY, "subtotal - discount + charges + gst + line_tax}", "subtotal - discount + charges + gst}"),
    ("phone: percent discount read as flat", PY, 'if v.get("discount_type") == "percent"', 'if v.get("discount_type") == "flat-never"'),
    ("server: total not checked", SERVER, 'if "grand_total" in request.model_fields_set and money(request.grand_total) != grand:', "if False:"),
    ("server: discount above subtotal allowed", SERVER, "if discount > subtotal:", "if False:"),
    ("server: line amount not checked", SERVER, 'if "amount" in line.model_fields_set and money(line.amount) != amount:', "if False:"),
    ("server (audit M02): discount not taken off the total", SERVER, "grand = subtotal - discount + charges + gst + line_tax", "grand = subtotal + charges + gst + line_tax"),
    ("server (audit M03): line GST divided by 1000", SERVER, "tax = money(amount * Decimal(str(line.tax_percent)) / 100)", "tax = money(amount * Decimal(str(line.tax_percent)) / 1000)"),
    ("server (audit M14): paise cut down, not half-up", SERVER, 'quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)', 'quantize(Decimal("0.01"), rounding="ROUND_DOWN")'),
    ("stock (audit M10): stock may go below zero", STOCK, '    if delta < 0:\n        query["quantity"] = {"$gte": -delta}\n', ""),
    ("stock: value may go below zero", STOCK, 'query["value"] = {"$gte": -amount(value_delta)}', "pass"),
    ("stock: value paise rounded half-even", STOCK, 'quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)', 'quantize(Decimal("0.01"), rounding="ROUND_HALF_EVEN")'),
    ("stock: an issue taken at no value", STOCK, '{"$multiply": [{"$divide": [old_value, old_qty]}, delta]}', "0"),
]


def guard(env: dict) -> int:
    run = subprocess.run([sys.executable, "-m", "pytest", "tests/money_guards", "-q", "-p", "no:cacheprovider", "-x"],
                         cwd="/app/backend", env={**os.environ, **env}, capture_output=True, text=True, timeout=240)
    return run.returncode


def main() -> int:
    survived = []
    clean = guard({})
    print("no mistake:", "GREEN" if clean == 0 else f"RED (exit {clean})")
    with tempfile.TemporaryDirectory(prefix="money_plant_") as tmp:
        for i, (name, path, old, new) in enumerate(MISTAKES):
            text = Path(path).read_text()
            assert text.count(old) >= 1, f"{name}: the line to change is not in {path}"
            copy = Path(tmp) / f"m{i}{Path(path).suffix}"
            copy.write_text(text.replace(old, new))
            caught = guard({ENV[path]: str(copy)}) != 0
            print("CAUGHT  " if caught else "SURVIVED", name)
            survived += [] if caught else [name]
    print(f"caught {len(MISTAKES) - len(survived)} of {len(MISTAKES)}; real files untouched")
    return 1 if clean or survived else 0


if __name__ == "__main__":
    sys.exit(main())
