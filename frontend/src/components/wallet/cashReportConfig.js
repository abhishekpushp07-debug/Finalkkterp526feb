// Column/tile layout of the Batch8 cash-spent reports (Z03–Z05). `total: 'sum'` adds the paise of the rows.
const money = (key, label) => ({ key, label, money: true, total: 'sum' });
const text = (key, label) => ({ key, label });
const count = (key, label) => ({ key, label, count: true, total: 'sum' });
const checked = { key: 'checked_status', label: 'Checking', status: true };

const groupMoney = [count('expense_count', 'Entries'), money('gross_spent', 'Spent'), money('reversed', 'Reversed'),
  money('net_spent', 'Net spent'), money('checked_amount', 'Checked'), money('unchecked_amount', 'Pending check'), money('rejected_amount', 'Rejected')];
const rowColumns = staff => [text('date', 'Date'), text('entry_no', 'Entry no.'), text('site', 'Site'), text('wallet', 'Wallet'),
  ...(staff ? [text('staff', 'Staff')] : []), text('category', 'Category'), text('paid_to', 'Paid to'), text('purpose', 'Purpose'),
  text('kind', 'Type'), text('reverses', 'Reverses'), money('amount', 'Amount'), checked];
const tiles = [['expense_count', 'Entries', 'count'], ['gross_spent', 'Spent'], ['reversed', 'Reversed'], ['net_spent', 'Net spent'],
  ['checked_amount', 'Checked'], ['unchecked_amount', 'Pending check'], ['rejected_amount', 'Rejected']];

export const CASH_REPORT_VIEWS = {
  Z03: { tables: ['sites', 'expenses'], tableLinks: ['expenses'], tiles: [['site_count', 'Sites', 'count'], ...tiles],
    tableColumns: { sites: [text('site', 'Site'), ...groupMoney], expenses: rowColumns(false) } },
  Z04: { tables: ['staff', 'expenses'], tableLinks: ['expenses'], tiles: [['staff_count', 'Staff', 'count'], ...tiles],
    tableColumns: { staff: [text('staff', 'Staff'), text('wallet', 'Wallet'), ...groupMoney], expenses: rowColumns(true) } },
  Z05: { tables: ['sites', 'expenses'], tableLinks: ['expenses'],
    tiles: [['unchecked_count', 'Pending entries', 'count'], ['gross_spent', 'Spent (pending)'], ['reversed', 'Reversed (pending)'],
      ['unchecked_amount', 'Net pending'], ['site_count', 'Sites', 'count'], ['oldest_pending_date', 'Oldest pending', 'text']],
    tableColumns: { sites: [text('site', 'Site'), count('expense_count', 'Pending entries'), money('gross_spent', 'Spent'), money('reversed', 'Reversed'),
      money('net_spent', 'Net pending')], expenses: rowColumns(true) } },
};
