"""Phase 2.3 (M3 'Trip se bill'): the usage-register bill for trips (usage_billing); one bill per site, same transporter bill no."""
from trip_register import TRIP
from usage_billing import make_bill as build


async def make_bill(user, body):
    return await build(TRIP, user, body, body.transporter_bill_no)
