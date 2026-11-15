// Staff and lenders keep their own engines; every other party settles bills like a supplier.
export const isSettlementParty = type => !!type && !['staff', 'lender'].includes(type);
