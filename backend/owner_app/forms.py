"""The 7 Create forms of pipeline v4, in the owner's order (each module registers its forms in create.TYPES)."""
from . import forms_goods  # noqa: F401  Supplier Challan, Individual Bill
from . import forms_pay  # noqa: F401  Payment
from . import forms_cash  # noqa: F401  Daily Kharch
from . import forms_receipt  # noqa: F401  Govt Receipt / RA bill
from . import forms_p2  # noqa: F401  P2 New Deal, P2 Receipt
