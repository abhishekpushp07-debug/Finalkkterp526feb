// One PAN rule for every Individual form (Parties, quick add, lender, salary staff).
export const cleanPan = value => (value || '').replace(/\s/g, '').toUpperCase().slice(0, 10);

export const panError = pan => (pan && !/^[A-Z]{5}[0-9]{4}[A-Z]$/.test(pan) ? 'PAN format: ABCDE1234F (5 letters, 4 digits, 1 letter)' : '');
