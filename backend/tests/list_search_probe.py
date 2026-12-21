"""Read-only probe: Payments and Daily Kharch search counts (ST7301 owner, WA2606 owner)."""
import json
import sys

from auth_session_helper import BASE_URL, login_session

PAY = ["PAY01551", "Supplier", "TEST", "UTR", "5000", "1,000"]
KHARCH = ["EXP00045", "Diesel", "TEST v4", "pipeline", "3", "wallet", "zzznothing"]


def counts(code, phone, path, key, words):
    s = login_session(code, phone)
    out = {}
    for word in words:
        r = s.get(f"{BASE_URL}/api/{path}", params={"search": word, "limit": 100})
        out[word] = (r.status_code, r.json().get("total"), [e.get(key) for e in r.json().get(path, [])][:3])
    return out


if __name__ == "__main__":
    print(json.dumps({"payments": counts("ST7301", "9111107301", "payments", "payment_no", PAY),
                      "expenses": counts("WA2606", "9111102606", "expenses", "expense_no", KHARCH) if "kharch" in sys.argv else {}}, indent=1))
