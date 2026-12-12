"""The 13 Create forms of pipeline v4, in the owner's order (each module registers its forms in create.TYPES): the first 7, then plan 12 Dec C."""
# ruff: noqa: I001  (the import order IS the Create menu order)
from . import forms_goods  # noqa: F401  Supplier Challan, Individual Bill
from . import forms_pay  # noqa: F401  Payment
from . import forms_cash  # noqa: F401  Daily Kharch
from . import forms_receipt  # noqa: F401  Govt Receipt / RA bill
from . import forms_p2  # noqa: F401  P2 New Deal, P2 Receipt
from . import forms_transfer  # noqa: F401  Site Transfer
from . import forms_labour  # noqa: F401  Labour entry (haazri)
from . import forms_usage  # noqa: F401  Trip, Kiraya
from . import forms_income  # noqa: F401  Other Income, Fee
from .create import TYPES

TYPES["other-income"] = TYPES.pop("other-income")   # the plan's order: ... Fee, Other Income last
