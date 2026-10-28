export const tradePaymentType = (types, partyType) => {
  const active = types.filter(type => type.is_active !== false);
  const specific = { labour: ['labour_payment', 'labour'], labour_contractor: ['labour_payment', 'labour'],
    subcontractor: ['subcontractor_payment', 'subcontractor'] }[partyType] || [];
  const own = specific.find(code => active.some(type => type.code === code));
  if (own) return own;
  const mapped = active.filter(type => type.party_type === partyType || (type.applicable_party_types || []).includes(partyType));
  if (mapped.length === 1) return mapped[0].code;
  return ['supplier', 'supplier_payment'].find(code => active.some(type => type.code === code)) || '';
};