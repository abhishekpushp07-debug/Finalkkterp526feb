"""The Payments form uses the same native salary/loan command, not a second writer."""
from fastapi import HTTPException

from deps import db
from financial_access import check
from payment_sources import payment_bank, salary_source, loan_site
from supplier_settlement import money


async def create_linked_payment(request, user):
    if request.source_loan_id and request.source_salary_slip_id:
        raise HTTPException(400, "Choose one payment source, not both salary and loan")
    if request.allocations or request.bill_references:
        raise HTTPException(409, "A salary/loan payment cannot also settle supplier invoices")
    bank_id = await payment_bank(user, request.is_cash, request.bank_account_id)
    if request.source_salary_slip_id:
        check(user, "salary_create")
        slip, staff, site = await salary_source(user, request.source_salary_slip_id)
        if (request.party_id != staff["masters_party_id"] or request.party_type != "staff"
                or request.site_id != site["id"] or request.payment_type != "staff_salary"):
            raise HTTPException(409, "Payment staff, site and type must match the salary slip")
        from routers.salary_v2 import create_salary_payment, SalaryPaymentRequest
        result = await create_salary_payment(SalaryPaymentRequest(slip_id=slip["id"], amount=request.amount,
            payment_date=request.payment_date, payment_mode="cash" if request.is_cash else "bank",
            bank_account_id=bank_id, remarks=request.remarks,
            party_bank_account_id=None if request.is_cash else request.party_bank_account_id), user)
        source_key = "source_salary_payment_id"
    else:
        check(user, "loan_manage")
        from routers.loans import _loan_record, add_payment
        from loan_models import PayReq
        loan = await _loan_record(request.source_loan_id, user)
        site = await loan_site(user, loan)
        if (request.party_id != loan.get("lender_party_id") or request.site_id != site["id"]
                or request.party_type != "lender" or request.payment_type != "loan_repayment"):
            raise HTTPException(409, "Payment lender, site and type must match the loan")
        principal, interest = request.loan_allocation_principal, request.loan_allocation_interest
        if principal is None or interest is None:
            raise HTTPException(400, "Specify the principal and interest parts of this loan payment")
        if money(principal + interest) != money(request.amount):
            raise HTTPException(400, "Principal and interest must equal the payment amount")
        result = await add_payment(loan["id"], PayReq(date=request.payment_date, amount_total=request.amount,
            allocation_principal=principal, allocation_interest=interest, bank_account_id=bank_id,
            remarks=request.remarks), user)
        source_key = "source_loan_payment_id"
    payment = await db.payments.find_one({"company_id": user["company_id"],
        source_key: result["payment"]["id"]}, {"_id": 0})
    if not payment:
        raise HTTPException(409, "Source payment mirror is missing; this save cannot complete")
    return {"message": "Payment recorded against its source", "payment": payment}