import { CheckFromReport } from './CheckFromReport';
// Batch15 views: checking (Q05 L08 O50 O55), approvals & exceptions (O51 O56), audit & users (O52 O53), control desk (O58 O60),
// party & data controls (V43 V44 V45 V47 O54 O57). Linked rows open the original entry in a new tab.
const money = (key, label, extra = {}) => ({ key, label, money: true, total: 'sum', ...extra });
const text = (key, label, extra = {}) => ({ key, label, ...extra });
const count = (key, label, total = 'sum', extra = {}) => ({ key, label, count: true, ...(total ? { total } : {}), ...extra });
const pct = (key, label) => ({ key, label, pct: true });
const chip = (key, label) => ({ key, label, status: true });
// Day counts are never added up; `over` paints the cell red above that many days.
const days = (key, label, over) => count(key, label, null, over == null ? {} : { over });
const loose = { total: null };
// Approval Workflow: bill / challan / payment / expense / govt receipt rows waiting for the checker get a Check button.
const checkAction = (row, data, testId, onRefresh) => <CheckFromReport row={row} testId={testId} onDone={onRefresh} />;
// Hero (first) tile is never alert-toned; phones show 50 cards at a time.
const base = (tables, titles, tableColumns, tiles, extra = {}) => ({ hero: true, sticky: true, mobilePage: 50, tables, titles, tableColumns, tiles, ...extra });
const severity = (label, words) => ({ key: 'severity', label, status: true, get: r => words[r.severity] || r.severity });
const ALERT_WORDS = { high: 'act now', medium: 'look today', low: 'for info' }, PRIORITY = { high: 'high', medium: 'medium', low: 'good to have' };

// ── Checking ──
const statusCols = (key, name) => [text(key, name), count('count', 'Entries'), count('checked', 'Passed'), count('unchecked', 'Unchecked'), count('flagged', '2nd opinion'),
  count('rejected', 'Rejected'), pct('checked_pct', 'Checked %'), money('amount', 'Value'), money('checked_amount', 'Passed value'), money('pending_amount', 'Waiting value')];
const pendingCols = (key, name) => [text(key, name), count('count', 'Entries'), count('unchecked', 'Unchecked'), count('flagged', '2nd opinion'), count('rejected', 'Rejected'),
  money('amount', 'Value'), money('pending_amount', 'Waiting value'), days('oldest_days', 'Oldest (days)', 30)];
const checkTiles = [['checked_pct', 'Checked', 'pct'], ['entry_count', 'Entries', 'count'], ['checked_count', 'Passed', 'count'], ['unchecked_count', 'Unchecked', 'count', 'warn'],
  ['flagged_count', '2nd opinion', 'count', 'warn'], ['rejected_count', 'Rejected', 'count', 'bad'], ['total_amount', 'Value of entries'], ['checked_amount', 'Passed value'],
  ['pending_amount', 'Waiting value'], ['module_count', 'Entry types', 'count'], ['site_count', 'Sites', 'count']];
const entryCols = [text('ref', 'Ref'), text('company_challan_no', 'Company Challan No'), text('party', 'Party'), text('kind', 'Type'), text('date', 'Date'), text('site', 'Site'), text('entered_on', 'Entered on'),
  text('entered_by', 'Entered by')];
const ageCols = (key, name) => [text(key, name), count('count', 'Entries'), money('amount', 'Value'), count('b0', '0–7 d'), count('b1', '8–15 d'), count('b2', '16–30 d'),
  count('b3', '31–60 d'), count('b4', '61–90 d'), count('b5', '90+ d'), days('oldest_days', 'Oldest (days)', 30), text('avg_days', 'Avg (days)')];
const stageCols = [text('step', 'Next step'), text('decider', 'Who decides', { wrap: true }), chip('stage', 'Stage'), count('count', 'Items'), money('amount', 'Value'), days('oldest_days', 'Oldest (days)', 30)];
const ruleCols = [chip('rule', 'Rule'), count('count', 'Hits', null), count('entries', 'Entries', null), money('amount', 'Value', loose)];
const groupCols = (key, name) => [text(key, name), count('count', 'Hits'), count('entries', 'Entries'), money('amount', 'Value')];

// ── Money KPIs (owner's rule) ──
const kpiCols = (key, name) => [text(key, name), money('total_income', 'Income'), money('total_cost', 'Kharcha'), money('net_profit', 'Net profit'), pct('net_margin_pct', 'Margin'),
  money('paid_out', 'Paid out'), money('cash_in', 'Govt cash in'), count('entries', 'Entries'), pct('checked_pct', 'Checked %')];

export const CONTROL_VIEWS = {
  'Supplier Unchecked List': base(['entries', 'by_supplier', 'by_kind', 'by_site'],
    { entries: 'Not passed by the checker yet — tap a row to open the entry', by_supplier: 'By supplier', by_kind: 'By entry type', by_site: 'By site' },
    { entries: [...entryCols, days('age_days', 'Age (days)', 30), money('amount', 'Amount'), chip('checked_status', 'Checking')],
      by_supplier: pendingCols('party', 'Supplier'), by_kind: pendingCols('kind', 'Type'), by_site: pendingCols('site', 'Site') },
    [['total_amount', 'Not passed (value)'], ['entry_count', 'Entries', 'count'], ['unchecked_count', 'Unchecked', 'count', 'warn'], ['flagged_count', '2nd opinion', 'count', 'warn'],
      ['rejected_count', 'Rejected', 'count', 'bad'], ['pending_amount', 'Waiting for checker'], ['supplier_count', 'Suppliers', 'count'], ['oldest_days', 'Oldest (days)', 'count'],
      ['bills_count', 'Bills', 'count'], ['challans_count', 'Challans', 'count'], ['payments_count', 'Payments', 'count']], { tableLinks: ['entries'] }),
  'Checking Summary': base(['by_module', 'by_site'], { by_module: 'All recorded history — by entry type', by_site: 'By site' },
    { by_module: statusCols('kind', 'Type'), by_site: statusCols('site', 'Site') }, checkTiles),
  'Checking Status': base(['by_module', 'by_site', 'by_checker', 'by_month', 'recent_checks'],
    { by_module: 'By entry type', by_site: 'By site', by_checker: 'Checkers — decisions and time spent', by_month: 'Month by month', recent_checks: 'Latest checking decisions — tap to open the entry' },
    { by_module: statusCols('kind', 'Type'), by_site: statusCols('site', 'Site'), by_month: statusCols('month', 'Month'),
      by_checker: [text('checker', 'Checker'), count('decisions', 'Decisions'), count('checked', 'Passed'), count('rejected', 'Rejected'), count('flagged', '2nd opinion'),
        count('blocked', 'Blocked (too fast)'), text('avg_seconds', 'Avg seconds'), text('last_check', 'Last check')],
      recent_checks: [text('ref', 'Ref'), text('party', 'Party'), text('when', 'When'), text('checker', 'Checker'), text('kind', 'Type'), text('site', 'Site'),
        money('amount', 'Amount', loose), text('seconds', 'Seconds'), text('comment', 'Comment', { wrap: true }), chip('result', 'Result')] },
    [...checkTiles, ['checker_count', 'Checkers', 'count'], ['avg_check_seconds', 'Avg check time (sec)', 'text'], ['blocked_count', 'Too-fast passes blocked', 'count', 'warn']],
    { tableLinks: ['recent_checks'] }),
  'Document Aging': base(['buckets', 'pending', 'by_module', 'by_site'],
    { buckets: 'How long entries have waited', pending: 'Waiting for the checker — oldest first, tap to open', by_module: 'By entry type', by_site: 'By site' },
    { buckets: [text('bucket', 'Waiting'), count('count', 'Entries'), money('amount', 'Value')], by_module: ageCols('kind', 'Type'), by_site: ageCols('site', 'Site'),
      pending: [...entryCols, days('age_days', 'Waiting (days)', 30), text('bucket', 'Age band'), money('amount', 'Amount'), chip('waiting', 'Waiting')] },
    [['pending_count', 'Waiting for checker', 'count'], ['pending_amount', 'Waiting value'], ['avg_days', 'Average wait (days)', 'text'], ['oldest_days', 'Oldest (days)', 'count'],
      ['over_30_count', 'Over 30 days', 'count', 'warn'], ['over_30_amount', 'Over 30 days (value)'], ['over_90_count', 'Over 90 days', 'count', 'bad'], ['flagged_count', '2nd opinion', 'count', 'warn']],
    { tableLinks: ['pending'] }),

  // ── Approvals & exceptions ──
  'Approval Workflow': base(['by_stage', 'waiting'], { by_stage: 'Where things are stuck', waiting: 'Waiting for a decision — oldest first, tap a row to open the entry' },
    { by_stage: stageCols, waiting: [text('ref', 'Entry'), text('party', 'Party / route'), text('site', 'Site'), text('date', 'Date'), text('step', 'Next step'),
      text('decider', 'Who decides', { wrap: true }), days('waiting_days', 'Waiting (days)', 30), money('amount', 'Value'), chip('stage', 'Stage')] },
    [['waiting_count', 'Waiting for a decision', 'count'], ['oldest_days', 'Oldest wait (days)', 'count'], ['over_7_count', 'Waiting 7+ days', 'count', 'warn'],
      ['checking_count', 'To check', 'count', 'warn'], ['flagged_count', '2nd opinion', 'count', 'warn'], ['rejected_count', 'Back for correction', 'count', 'bad'],
      ['billing_count', 'Challans to bill', 'count'], ['to_bill_amount', 'Value to bill (bill-correction wale alag)'], ['transfer_count', 'Transfers mid-way', 'count'], ['stock_count_count', 'Stock counts', 'count'],
      ['opening_count', 'Openings to verify', 'count'], ['new_user_count', 'New users waiting', 'count', 'warn']],
    { tableLinks: ['waiting'], actions: { waiting: checkAction }, actionLabels: { waiting: 'Check' } }),
  'Exception Report': base(['by_rule', 'exceptions', 'by_kind', 'by_site'],
    { by_rule: 'By rule (an entry can hit two rules)', exceptions: 'Every exception — tap a row to open the entry', by_kind: 'By entry type', by_site: 'By site' },
    { by_rule: ruleCols, by_kind: groupCols('kind', 'Type'), by_site: groupCols('site', 'Site'),
      exceptions: [text('ref', 'Ref'), text('party', 'Party'), text('kind', 'Type'), text('date', 'Date'), text('site', 'Site'), text('entered_on', 'Entered on'),
        days('days_late', 'Days late', 30), money('amount', 'Amount', loose), text('reason', 'Why caught', { wrap: true }), chip('rule', 'Rule'), chip('checked_status', 'Checking')] },
    [['exception_count', 'Exceptions', 'count'], ['entry_count', 'Entries caught', 'count'], ['exception_amount', 'Value of caught entries'],
      ['duplicate_count', 'Possible duplicates', 'count', 'bad'], ['late_count', 'Late entries', 'count', 'warn'], ['biggest_count', 'Biggest 5% (entries)', 'count'],
      ['rejected_count', 'Rejected', 'count', 'bad'], ['flagged_count', '2nd opinion', 'count', 'warn'], ['reversal_count', 'Cancelled / reversed', 'count', 'warn'],
      ['deleted_count', 'Deleted', 'count', 'bad'], ['checked_entry_count', 'Entries looked at', 'count']], { tableLinks: ['exceptions'] }),

  // ── Audit & users ──
  'Audit Trail': base(['events', 'by_user', 'by_action', 'by_module'],
    { events: 'Every saved change, newest first — tap a row to open the record', by_user: 'By person', by_action: 'By action', by_module: 'By record type' },
    { events: [text('when', 'When'), text('user', 'Who'), chip('action', 'Action'), text('module', 'What'), text('ref', 'Ref'), text('site', 'Site'),
      text('fields', 'Fields changed', { wrap: true }), money('amount', 'Amount', loose)],
      by_user: [text('user', 'Who'), count('actions', 'Changes'), count('created', 'Created'), count('edited', 'Edited'), count('deleted', 'Deleted'), count('checked', 'Checking'),
        text('last_action', 'Last action')],
      by_action: [chip('action', 'Action'), count('count', 'Changes')], by_module: [text('module', 'Record type'), count('count', 'Changes')] },
    [['action_count', 'Changes', 'count'], ['user_count', 'People', 'count'], ['created_count', 'Created', 'count'], ['edited_count', 'Edited', 'count'],
      ['deleted_count', 'Deleted', 'count', 'bad'], ['checking_count', 'Checking decisions', 'count'], ['reversed_count', 'Cancelled / reversed', 'count', 'warn'],
      ['shown_count', 'Listed', 'count'], ['hidden_count', 'Automatic writes (not listed)', 'count']], { tableLinks: ['events'] }),
  'User Activity': base(['users', 'by_day'], { users: 'Per user — logins, entries and checking', by_day: 'Day by day' },
    { users: [text('user', 'User'), text('role', 'Role'), text('phone', 'Phone'), text('sites', 'Sites', { wrap: true }), count('logins', 'Logins'), text('last_login', 'Last login'),
      count('created', 'Created'), count('edited', 'Edited'), count('deleted', 'Deleted'), count('checks', 'Checks'), text('last_action', 'Last action'),
      chip('activity', 'Activity'), chip('access', 'Access')],
      by_day: [text('day', 'Day'), count('changes', 'Changes'), count('active_users', 'Active users', null)] },
    [['user_count', 'Users', 'count'], ['active_count', 'Active', 'count'], ['login_count', 'Logins', 'count'], ['change_count', 'Changes', 'count'],
      ['check_count', 'Checking decisions', 'count'], ['idle_count', 'No activity', 'count', 'warn'], ['pending_access_count', 'Waiting for access', 'count', 'warn']]),

  // ── Control desk ──
  'Operations Summary': base(['alerts', 'approvals', 'exceptions', 'by_module', 'by_site'],
    { alerts: 'Alerts — red = act now, amber = look today', approvals: 'Waiting for a decision', exceptions: 'Exceptions by rule', by_module: 'Entries by type (period)', by_site: 'By site' },
    { alerts: [text('alert', 'Alert', { wrap: true }), text('area', 'Area'), count('count', 'Items', null), severity('Severity', ALERT_WORDS)], approvals: stageCols,
      exceptions: [chip('rule', 'Rule'), count('count', 'Hits', null)], by_module: statusCols('kind', 'Type'),
      by_site: [...statusCols('site', 'Site'), days('oldest_pending_days', 'Oldest waiting (days)', 30)] },
    [['alert_count', 'Alerts', 'count'], ['waiting_count', 'Waiting for a decision', 'count', 'warn'], ['pending_count', 'Waiting for checker', 'count', 'warn'],
      ['pending_amount', 'Waiting value'], ['checked_pct', 'Checked (period)', 'pct'], ['over_30_count', 'Waiting 30+ days', 'count', 'bad'],
      ['oldest_waiting_days', 'Oldest wait (days)', 'count'], ['exception_count', 'Exceptions', 'count', 'warn'], ['rejected_count', 'Rejected', 'count', 'bad'],
      ['to_bill_amount', 'Challans to bill'], ['entry_count', 'Entries (period)', 'count'], ['total_amount', 'Value (period)']]),
  'KPI Dashboard': base(['by_month', 'by_site'], { by_month: 'Month by month', by_site: 'By site' }, { by_month: kpiCols('month', 'Month'),
    by_site: [...kpiCols('site', 'Site'), count('pending', 'Waiting')] },
    [['net_profit', 'Net profit'], ['total_income', 'Income'], ['total_cost', 'Kharcha'], ['gross_profit', 'Gross profit'], ['net_margin_pct', 'Net margin', 'pct'],
      ['paid_out', 'Paid out'], ['cash_in', 'Govt cash in'], ['entry_count', 'Entries', 'count'], ['checked_pct', 'Checked', 'pct'], ['pending_count', 'Waiting for checker', 'count', 'warn'],
      ['rejected_count', 'Rejected', 'count', 'bad'], ['exception_count', 'Exceptions', 'count', 'warn'], ['missing_history_count', 'Needs review', 'count', 'warn']]),

  // ── Party & data controls ──
  'Credit Analysis': base(['parties', 'families'], { parties: 'Per party on the date — biggest exposure first', families: 'By position type' },
    { parties: [text('party', 'Party'), text('type', 'Type'), money('we_owe', 'We owe'), money('retention_held', 'of which retention'), money('tds_held', 'of which Individual TDS'),
      money('they_owe', 'They owe us'), money('advance', 'of which advance'), money('net', 'Net'), text('last_activity', 'Last entry'), days('idle_days', 'Idle (days)', 90), chip('risk', 'Risk')],
      families: [text('family', 'Position'), text('side', 'Side'), count('count', 'Rows', null), money('amount', 'Amount', loose)] },
    [['they_owe_amount', 'They owe us'], ['we_owe_amount', 'We owe'], ['net_amount', 'Net (they owe − we owe)'], ['advance_amount', 'Advances not adjusted'],
      ['deferred_amount', 'Deferred retention claims'], ['largest_exposure', 'Largest single exposure'], ['exposed_party_count', 'Parties holding our money', 'count'],
      ['high_risk_count', 'High risk', 'count', 'bad'], ['party_count', 'Parties', 'count'], ['missing_history_count', 'Needs review', 'count', 'warn']],
    { sources: ['deferred_claims', 'missing_history'] }),
  'New Parties': base(['parties', 'by_type'], { parties: 'Added in the period — newest first', by_type: 'By party type' },
    { parties: [text('party', 'Party'), text('type', 'Type'), text('added_on', 'Added on'), text('first_entry', 'First entry'), count('entries', 'Entries'), text('phone', 'Phone'),
      text('gstin', 'GSTIN'), text('pan', 'PAN'), money('billed', 'Billed'), money('paid', 'Paid'), chip('use', 'Use')],
      by_type: [text('type', 'Type'), count('count', 'New'), count('in_use', 'In use'), money('billed', 'Billed'), money('paid', 'Paid')] },
    [['new_count', 'New parties', 'count'], ['in_use_count', 'In use', 'count'], ['unused_count', 'No entry yet', 'count', 'warn'], ['gstin_count', 'With GSTIN', 'count'],
      ['pan_count', 'With PAN', 'count'], ['billed_amount', 'Billed'], ['paid_amount', 'Paid']]),
  'Inactive Parties': base(['parties'], { parties: 'No entry for 1800+ days or never used — longest idle first' },
    { parties: [text('party', 'Party'), text('type', 'Type'), text('last_activity', 'Last entry'), text('last_kind', 'Last entry type'), days('idle_days', 'Idle (days)'),
      count('entries', 'Entries'), text('added_on', 'Added on'), text('phone', 'Phone'), money('we_owe', 'We owe'), money('they_owe', 'They owe us'), chip('state', 'State'),
      chip('master', 'Master')] },
    [['inactive_count', 'Inactive (1800+ days)', 'count'], ['never_used_count', 'Never used', 'count'], ['open_money_count', 'Still with money open', 'count', 'bad'],
      ['we_owe_amount', 'We still owe them'], ['they_owe_amount', 'They still owe us'], ['active_count', 'Active parties', 'count'], ['party_count', 'All parties', 'count'],
      ['threshold_days', 'Inactive after (days)', 'count']]),
  'Party Compliance Status': base(['parties'], { parties: 'Per party — problems first' },
    { parties: [text('party', 'Party'), text('type', 'Type'), chip('result', 'Result'), text('gstin', 'GSTIN'), chip('gstin_status', 'GSTIN check'), text('pan', 'PAN'),
      chip('pan_status', 'PAN check'), chip('pan_match', 'GSTIN ↔ PAN'), text('phone', 'Phone'), text('bank', 'Bank'), money('gst_charged', 'GST charged'),
      text('issues', 'Issues', { wrap: true })] },
    [['attention_count', 'Need attention', 'count'], ['gst_risk_count', 'GST at risk', 'count', 'bad'], ['gst_at_risk_amount', 'GST credit at risk'], ['ok_count', 'All in order', 'count'],
      ['party_count', 'Parties', 'count'], ['gstin_missing_count', 'GSTIN missing', 'count', 'warn'], ['gstin_invalid_count', 'GSTIN wrong format', 'count', 'bad'],
      ['pan_missing_count', 'PAN missing', 'count', 'warn'], ['pan_invalid_count', 'PAN wrong format', 'count', 'bad'], ['mismatch_count', 'GSTIN–PAN mismatch', 'count', 'bad']]),
  'Data Quality': base(['checks', 'problems'], { checks: 'Checks — red = high, amber = medium', problems: 'Every problem — tap a row to open the entry' },
    { checks: [text('check', 'Check'), severity('Priority', PRIORITY), count('count', 'Problems'), text('fix', 'How to fix', { wrap: true }), chip('result', 'Result')],
      problems: [text('what', 'Where'), text('check', 'Problem'), text('detail', 'Detail', { wrap: true }), money('amount', 'Amount', loose), severity('Priority', PRIORITY)] },
    [['issue_count', 'Problems found', 'count'], ['high_count', 'High', 'count', 'bad'], ['medium_count', 'Medium', 'count', 'warn'], ['low_count', 'Low', 'count'],
      ['check_count', 'Checks run', 'count'], ['clean_count', 'Checks clean', 'count'], ['party_count', 'Parties checked', 'count'], ['entry_count', 'Entries checked', 'count']],
    { tableLinks: ['problems'] }),
  'Compliance Checklist': base(['checklist', 'details'], { checklist: 'GST / TDS duties and internal controls', details: 'What needs action — tap a row to open the entry' },
    { checklist: [text('check', 'Check', { wrap: true }), count('count', 'Items', null), money('amount', 'Amount', loose), text('detail', 'What to do', { wrap: true }), chip('result', 'Result')],
      details: [text('what', 'Where'), text('check', 'Check', { wrap: true }), text('detail', 'Detail', { wrap: true }), money('amount', 'Amount', loose)] },
    [['attention_count', 'Need action', 'count'], ['ok_count', 'In order', 'count'], ['info_count', 'For your filing', 'count'], ['check_count', 'Checks', 'count'],
      ['gst_at_risk_amount', 'GST credit at risk'], ['tds_to_deposit_amount', 'Individual TDS to deposit'], ['govt_tds_amount', 'Govt TDS (26AS)'], ['govt_gst_tds_amount', 'GST TDS by govt']],
    { tableLinks: ['details'] }),
};
