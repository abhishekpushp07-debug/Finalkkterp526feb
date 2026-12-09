"""Plan 9 Dec pocket 11: a Tally list / Day Book upload is read only when the whole XML file is complete and well-formed.
ST7301: the saved list and Day Book are copied first and put back at the end (the good test file replaces them only for a moment)."""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
import maker_peek  # noqa: E402
from ca_book import tally_daybook as td, tally_list as tl  # noqa: E402
from fastapi import HTTPException  # noqa: E402

LIST = ('<?xml version="1.0" encoding="UTF-8"?><ENVELOPE><BODY><DATA><TALLYMESSAGE>'
        '<LEDGER NAME="P11 Test Bank &amp; Co" RESERVEDNAME=""><PARENT>Bank Accounts</PARENT></LEDGER>'
        '<LEDGER NAME="P11 Test Party"><PARENT>Sundry Creditors</PARENT></LEDGER>'
        '<GROUP NAME="Sundry Creditors"><PARENT>Current Liabilities</PARENT></GROUP><VOUCHERTYPE NAME="Payment"><PARENT>Payment</PARENT></VOUCHERTYPE>'
        '</TALLYMESSAGE></DATA></BODY></ENVELOPE>')
DAYBOOK = ('<ENVELOPE><BODY><DATA><TALLYMESSAGE><VOUCHER VCHTYPE="Payment"><DATE>20261201</DATE><GUID>abc-1</GUID><VOUCHERTYPENAME>Payment</VOUCHERTYPENAME>'
           '<VOUCHERNUMBER>11</VOUCHERNUMBER><PARTYLEDGERNAME>P11 Test Party</PARTYLEDGERNAME><ALLLEDGERENTRIES.LIST><LEDGERNAME>P11 Test Party</LEDGERNAME><AMOUNT>-100.00</AMOUNT>'
           '</ALLLEDGERENTRIES.LIST><ALLLEDGERENTRIES.LIST><LEDGERNAME>P11 Test Bank</LEDGERNAME><AMOUNT>100.00</AMOUNT></ALLLEDGERENTRIES.LIST></VOUCHER>'
           '</TALLYMESSAGE></DATA></BODY></ENVELOPE>')
BOMB = '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;">]><ENVELOPE><LEDGER NAME="&b;"><PARENT>X</PARENT></LEDGER></ENVELOPE>'


async def tried(save, user, raw):
    try:
        await save(user, "p11.xml", raw)
        return "saved"
    except HTTPException as e:
        return e.status_code, e.detail[:70]


async def main():
    out = {}
    m = await maker_peek.maker(start="2026-12-01", end="2026-12-09")
    user, cid = m.user, m.cid
    keep_list = db.ca_tally_lists.find_one({"company_id": cid}, {"_id": 0})
    keep_day = db.ca_tally_daybooks.find_one({"company_id": cid}, {"_id": 0})
    try:
        out["1 good list saved"] = (await tried(tl.save, user, LIST.encode()), [x["name"] for x in db.ca_tally_lists.find_one({"company_id": cid})["ledgers"]])
        cut = LIST[: LIST.index("</LEDGER>", LIST.index("P11 Test Party")) + 9].replace("P11 Test Party", "P11 Cut Party")   # stops after one whole ledger
        out["2 cut list (one whole ledger inside) refused, last list kept"] = (await tried(tl.save, user, cut.encode()),
                                                                                [x["name"] for x in db.ca_tally_lists.find_one({"company_id": cid})["ledgers"]])
        out["3 DOCTYPE / ENTITY refused"] = await tried(tl.save, user, BOMB.encode())
        out["4 UTF-16 Tally export reads"] = await tried(tl.save, user, LIST.replace("UTF-8", "UTF-16").encode("utf-16"))
        out["5 good Day Book saved; broken one refused, last kept"] = (await tried(td.save, user, DAYBOOK.encode()), await tried(td.save, user, DAYBOOK[:-30].encode()),
                                                                        db.ca_tally_daybooks.find_one({"company_id": cid})["count"])
        out["6 not XML at all refused"] = await tried(td.save, user, b"Date,Amount\n2026-12-01,100\n")
    finally:
        if keep_list:
            db.ca_tally_lists.replace_one({"company_id": cid}, keep_list, upsert=True)
        if keep_day:
            db.ca_tally_daybooks.replace_one({"company_id": cid}, keep_day, upsert=True)
    out["7 saved list + Day Book put back"] = (db.ca_tally_lists.find_one({"company_id": cid}, {"_id": 0}) == keep_list,
                                               db.ca_tally_daybooks.find_one({"company_id": cid}, {"_id": 0}) == keep_day)
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
