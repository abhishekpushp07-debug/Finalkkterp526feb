import api from './managedAxios';

// Account selectors must not silently show only the first default page.
export const loadBankOptions = async () => {
  const accounts = new Map();
  let page = 1, total;
  do {
    const { data } = await api.get('/api/bank-accounts', { params: { page, limit: 100 } });
    const rows = data.accounts || data.bank_accounts || [];
    total = data.total ?? rows.length;
    if (!rows.length) break;
    rows.forEach(account => accounts.set(account.id, account));
    page += 1;
  } while ((page - 1) * 100 < total);
  return [...accounts.values()];
};

// Bank name + account name + last 4 digits, so two accounts of one bank can be told apart.
export const bankAccountLabel = b => [b.bank_name, b.account_name, b.account_no ? `A/C ••••${String(b.account_no).slice(-4)}` : ''].filter(Boolean).join(' · ');
