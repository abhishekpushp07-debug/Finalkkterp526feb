// Batch14 views: work programme progress (J28 WPT1 WPT2), material vs plan (J30 WPM1–3 WPS1–5), resources & activity (J29 J31–J36).
const money = (key, label, extra = {}) => ({ key, label, money: true, total: 'sum', ...extra });
const text = (key, label, extra = {}) => ({ key, label, ...extra });
const count = (key, label, total = 'sum') => ({ key, label, count: true, ...(total ? { total } : {}) });
const qty = (key, label, total = 'sum') => ({ key, label, qty: true, ...(total ? { total } : {}) });
const pct = (key, label) => ({ key, label, pct: true });
const chip = (key, label) => ({ key, label, status: true });
// Fark columns are highlighted (see SectionReportView DIFF): up = more is good, down = more is bad, any = every gap needs a look.
const diff = (col, dir) => ({ ...col, diff: dir });
const missing = ['missing_programme'];
const base = (tables, titles, tableColumns, tiles, extra = {}) => ({ hero: true, sticky: true, tables, titles, tableColumns, tiles, sources: missing, ...extra });

// ── Progress ──
const site = text('site', 'Site');
const stageRows = [site, text('stage', 'Stage'), text('month', 'As-of month'), pct('planned_month', 'Planned (month)'), pct('achieved_month', 'Achieved (month)'),
  pct('planned_cum', 'Planned (cum.)'), pct('achieved_cum', 'Achieved (cum.)'), diff(pct('gap', 'Gap (pts)'), 'up'), pct('remaining', 'Left to do'), chip('status', 'Status')];
const siteRows = [site, text('project', 'Project'), count('stages', 'Stages'), count('behind', 'Behind'), pct('planned_cum', 'Planned %'), pct('achieved_cum', 'Work done % (WP)'),
  diff(pct('gap', 'Gap (pts)'), 'up'), money('work_order', 'Work order'), money('billed', 'Govt billed (gross)'), pct('billing_pct', 'Billed %'),
  diff(pct('physical_vs_billing', 'Work done − billed (pts)'), 'any'), text('billing_basis', 'Billing basis', { wrap: true }), chip('status', 'Status')];
const progressTiles = [['achieved_cum', 'Work done % (WP)', 'pct'], ['planned_cum', 'Planned %', 'pct'], ['gap', 'Gap (pts)', 'pct'], ['billing_pct', 'Govt billed %', 'pct'],
  ['physical_vs_billing', 'Work done − billed (pts)', 'pct'], ['billed_to_date', 'Govt billed to date'], ['stage_count', 'Stages', 'count'], ['behind_count', 'Behind', 'count'],
  ['ahead_count', 'Ahead', 'count'], ['complete_count', 'Complete', 'count'], ['site_count', 'Sites', 'count'], ['missing_programme_count', 'No programme date', 'count']];
const monthRows = [site, text('stage', 'Stage'), text('month', 'Month'), pct('planned', 'Planned'), pct('achieved', 'Achieved'), pct('planned_cum', 'Planned (cum.)'),
  pct('achieved_cum', 'Achieved (cum.)'), diff(pct('gap', 'Gap (pts)'), 'up')];
const projectRows = [text('project', 'Project'), money('work_order', 'Work order'), count('sites_in_project', 'Sites in project'), count('sites_here', 'Sites shown'),
  money('billed', 'Govt billed (gross)'), pct('billing_pct', 'Billed %'), chip('status', 'Basis')];
const slipRows = [site, text('stage', 'Stage'), pct('planned_cum', 'Planned (cum.)'), pct('achieved_cum', 'Achieved (cum.)'), diff(pct('gap', 'Slip (pts)'), 'up'), pct('remaining', 'Left to do'),
  pct('next_target', 'Next month target'), text('last_month', 'Plan ends'), count('months_left', 'Months left', null), pct('needed_per_month', 'Needed / month'),
  chip('slip_level', 'Level'), text('plan_note', 'Note')];

// ── Material vs plan ──
const item = [site, text('item_name', 'Item'), text('unit', 'Unit')];
const twoExec = [qty('wp_qty', 'WP executed'), qty('stock_qty', 'Stock used'), diff(qty('wp_vs_stock_qty', 'WP − stock'), 'any')];
// Target vs executed and WP vs stock: each fark in its own column, qty block then value block.
const execBlock = [qty('target_qty', 'Target qty'), qty('wp_qty', 'Executed qty (WP)'), diff(qty('var_qty', 'Executed − target (qty)'), 'down'), qty('stock_qty', 'Stock used qty'),
  diff(qty('wp_vs_stock_qty', 'WP − stock (qty)'), 'any'), money('target_amt', 'Target value'), money('wp_amt', 'Executed value (WP)'),
  diff(money('var_amt', 'Executed − target (value)'), 'down'), money('stock_amt', 'Stock used value'), diff(money('wp_vs_stock_amt', 'WP − stock (value)'), 'any'),
  money('qty_effect', 'Qty effect'), money('price_effect', 'Price effect')];
const stageItemRows = [site, text('stage', 'Stage'), text('item_name', 'Item'), text('unit', 'Unit'), ...execBlock,
  chip('wp_source', 'WP from'), chip('qty_status', 'Qty'), chip('amt_status', 'Value')];
const itemRows = [...item, count('stages', 'Stages'), ...execBlock, chip('qty_status', 'Qty'), chip('amt_status', 'Value')];
const materialTiles = [['wp_executed_value', 'WP executed value'], ['target_value', 'Target value'], ['variance_value', 'Executed − target (value)'], ['stock_used_value', 'Stock used value'],
  ['wp_vs_stock_value', 'WP − stock (value)'], ['bought_value', 'Material bought (bills)'], ['differing_rows', 'Rows where WP ≠ stock', 'count'], ['unplanned_rows', 'Unplanned rows', 'count'],
  ['row_count', 'Rows', 'count'], ['item_count', 'Items', 'count'], ['stage_count', 'Stages', 'count']];
const pivotView = data => base(['pivot'], { pivot: 'Material by stage — WP executed qty per stage (highlighted = WP ≠ stock used)' }, {
  pivot: [...item, ...(data.sections?.stage_columns || []).map(c => qty(c.key, c.label)), qty('wp_qty', 'WP executed (all)'), qty('stock_qty', 'Stock used'),
    diff(qty('wp_vs_stock_qty', 'WP − stock'), 'any'), money('wp_amt', 'WP value'), money('stock_amt', 'Stock value')] }, materialTiles);
const trendRows = [site, text('month', 'Month'), money('target_value', 'Target'), money('actual_value', 'Actual use'), diff(money('variance', 'Variance'), 'down'),
  money('cum_target', 'Target (cum.)', { total: null }), money('cum_actual', 'Actual (cum.)', { total: null }), diff(money('cum_variance', 'Variance (cum.)', { total: null }), 'down'),
  chip('status', 'Status'), chip('coverage', 'Coverage')];
const trendTiles = [['actual_value', 'Actual use (value)'], ['target_value', 'Target (value)'], ['variance_value', 'Variance'], ['var_value', 'Variance'],
  ['month_count', 'Months', 'count'], ['no_use_months', 'Months with no use', 'count']];
const stockTiles = [['item_count', 'Items', 'count'], ['short_count', 'Short now', 'count'], ['differing_rows', 'Rows where WP ≠ stock', 'count'], ['short_30_count', 'Short in 30 days', 'count'],
  ['short_90_count', 'Short in 90 days', 'count'], ['blocked_value', 'Blocked in excess stock'], ['excess_count', 'Items in excess', 'count'],
  ['high_risk_stages', 'High-risk stages', 'count'], ['medium_risk_stages', 'Medium-risk stages', 'count'], ['short_item_count', 'Items jointly short', 'count']];

// ── Resources, contractors and activity ──
const partyRows = [text('party', 'Party'), site, text('type', 'Type'), money('billed', 'Billed (kharcha)'), money('paid', 'Paid'), money('retention_held', 'Retention held'),
  money('payable_now', 'Payable now'), money('advance', 'Advance (not adjusted)'), money('net_position', 'Net position')];
const partyTiles = [['billed', 'Billed (kharcha) in period'], ['paid', 'Paid in period'], ['payable_now', 'Payable now'], ['retention_held', 'Retention held'],
  ['advance', 'Advance not adjusted'], ['liability', 'Total liability'], ['party_count', 'Parties', 'count']];
const partyView = name => base(['parties', 'monthly', 'bills'], { parties: `${name} — by party and site`, monthly: 'Month by month: billed vs paid', bills: 'Bills and their settlement' }, {
  parties: partyRows, monthly: [text('month', 'Month'), money('billed', 'Billed'), money('paid', 'Paid'), money('gap', 'Billed − paid')],
  bills: [text('bill_no', 'Bill no.'), text('bill_date', 'Date'), text('supplier', 'Party'), site, money('invoice_amount', 'Bill'), money('allocated_amount', 'Settled'),
    money('retention_held', 'Retention held'), money('payable_now', 'Payable now'), chip('checked', 'Checking')] }, partyTiles, { tableLinks: ['bills'] });
const activityRows = [text('group', 'Group'), text('line', 'Line'), count('entries', 'Entries'), money('amount', 'Amount', { total: null })];
const entryRows = [text('date', 'Date'), text('family', 'Kharcha type'), site, text('party', 'Party'), text('ref', 'Ref', { wrap: true }), money('amount', 'Kharcha')];
const materialRows = [text('item_name', 'Item'), text('unit', 'Unit'), qty('qty', 'Qty used'), money('value', 'Value')];
const flowTiles = [['profit_effect', 'Profit effect (income − kharcha)'], ['income', 'Income'], ['kharcha', 'Kharcha'], ['paid_out', 'Paid out'], ['govt_cash_in', 'Govt money in'],
  ['material_used_value', 'Material used'], ['missing_history_count', 'Needs review', 'count']];
const lineRows = [text('line', 'Line'), money('this_month', 'This month', { total: null }), money('previous_month', 'Previous month', { total: null }), money('change', 'Change', { total: null })];
const progressShort = [site, pct('planned_cum', 'Planned %'), pct('achieved_cum', 'Work done % (WP)'), diff(pct('gap', 'Gap (pts)'), 'up'), pct('billing_pct', 'Billed %'), chip('status', 'Status')];

export const PROGRESS_VIEWS = {
  'Progress Tracking': base(['sites', 'stages', 'projects'], { sites: 'Work done (WP) beside govt billing — highlighted where they differ', stages: 'Stages as of the month',
    projects: 'Project work order and billing' }, { sites: siteRows, stages: stageRows, projects: projectRows }, progressTiles),
  'Planned vs Achieved': base(['stages', 'months', 'sites'], { stages: 'Stages: this month and cumulative', months: 'Stage × month (cumulative; highlighted = behind or ahead)',
    sites: 'Site overall with govt billing beside it' }, { stages: stageRows, months: monthRows, sites: siteRows }, progressTiles),
  'Slippage & Critical Stages': base(['slipping', 'stages'], { slipping: 'Stages behind plan (worst first)', stages: 'All planned stages' }, { slipping: slipRows, stages: slipRows },
    [['slipping_count', 'Stages slipping', 'count'], ['critical_count', 'Critical (> 20 pts)', 'count'], ['worst_slip', 'Worst slip (pts)', 'pct'], ...progressTiles]),
  'Target vs Executed': base(['stage_items', 'items'], { stage_items: 'Stage × item: target vs executed vs stock used (red = above target, amber = below target; amber row = WP ≠ stock)', items: 'Item totals across stages' },
    { stage_items: stageItemRows, items: itemRows }, materialTiles),
  'Material by Stage': pivotView,
  'Monthly Trend vs Target': base(['months', 'stage_months'], { months: 'Month by month (site total)', stage_months: 'Stage by month' }, { months: trendRows,
    stage_months: [site, text('month', 'Month'), text('stage', 'Stage'), money('target_value', 'Target'), money('actual_value', 'Actual use'), diff(money('variance', 'Variance'), 'down'), chip('status', 'Status')] }, trendTiles),
  'Monthly Movement vs Plan': base(['months', 'items'], { months: 'Month totals (value)', items: 'Item by month: target vs actual use' }, {
    months: [site, text('month', 'Month'), money('target_value', 'Target'), money('actual_value', 'Actual use'), diff(money('var_value', 'Variance'), 'down'), chip('status', 'Status'), chip('coverage', 'Coverage')],
    items: [site, text('month', 'Month'), text('item_name', 'Item'), text('unit', 'Unit'), qty('target_qty', 'Target qty'), qty('actual_qty', 'Actual qty'), diff(qty('var_qty', 'Qty variance'), 'down'),
      money('target_value', 'Target value'), money('actual_value', 'Actual value'), diff(money('var_value', 'Value variance'), 'down'), chip('status', 'Status')] }, trendTiles),
  'Stock vs Planned Requirement': base(['items'], { items: 'Item: remaining need vs usable stock (minus gap = short; highlighted = WP ≠ stock used)' }, {
    items: [...item, qty('planned_qty', 'Planned'), qty('target_qty', 'Target'), ...twoExec, qty('remaining_qty', 'Remaining need'), qty('on_hand', 'On hand now'),
      diff(qty('gap_qty', 'Gap (on hand − remaining)'), 'up'), diff(qty('baseline_gap_qty', 'On hand − full target'), 'up'), chip('status', 'Status')] }, stockTiles),
  'Next 30/60/90 Day Need': base(['items'], { items: 'Planned need in the next 30 / 60 / 90 days (cumulative) vs stock on hand' }, {
    items: [...item, qty('need_30', 'Need 30 d'), qty('need_60', 'Need 60 d'), qty('need_90', 'Need 90 d'), qty('on_hand', 'On hand now', null), qty('short_30', 'Short 30 d'),
      qty('short_60', 'Short 60 d'), qty('short_90', 'Short 90 d'), chip('status', 'Status')] }, stockTiles),
  'Stage Availability Risk': base(['stages', 'items'], { stages: 'Stage risk (worst first)', items: 'Item: all stages’ need vs one shared stock' }, {
    stages: [site, text('stage', 'Stage'), count('items_needed', 'Items needed'), count('items_short', 'Items short'), pct('worst_short_pct', 'Worst short %'), chip('risk', 'Risk')],
    items: [...item, qty('joint_need', 'Need (all stages)'), qty('on_hand', 'On hand (shared)'), qty('joint_short', 'Joint short'), pct('short_pct', 'Short %'),
      count('stages_needing', 'Stages needing', null), chip('risk', 'Risk')] }, stockTiles),
  'Excess / Dead Stock vs Plan': base(['items'], { items: 'Stock beyond the unfinished plan' }, {
    items: [...item, qty('on_hand', 'On hand'), qty('future_need', 'Unfinished need'), qty('excess_qty', 'Excess'), money('rate', 'Rate', { total: null }), money('blocked_value', 'Blocked value'),
      text('last_used', 'Last used'), count('days_idle', 'Days idle', null), chip('status', 'Status')] }, stockTiles),
  'Material vs Budget': base(['sites', 'items'], { sites: 'Site: budget (target) vs WP executed vs stock used', items: 'Item totals' }, {
    sites: [site, money('target_value', 'Budget (target)'), money('wp_executed_value', 'WP executed'), diff(money('variance_value', 'Executed − target'), 'down'), money('stock_used_value', 'Stock used'),
      diff(money('wp_vs_stock_value', 'WP − stock'), 'any'), money('bought_value', 'Material bought (bills)')], items: itemRows }, materialTiles),
  'Resource Utilization': base(['resources', 'parties'], { resources: 'Resource type: kharcha vs paid vs due', parties: 'Parties' }, {
    resources: [text('resource', 'Resource'), count('entries', 'Entries'), money('kharcha', 'Kharcha'), money('paid', 'Paid'), money('payable_now', 'Payable now'), money('advance', 'Advance')],
    parties: partyRows }, [['kharcha', 'Kharcha in period'], ['paid', 'Paid in period'], ['payable_now', 'Payable now'], ['utilisation', 'Utilisation %', 'text']]),
  'Labour Analysis': partyView('Labour contractors'),
  'Subcontractor Performance': partyView('Subcontractors'),
  'Equipment Utilization': base(['equipment', 'charges', 'assignments'], { equipment: 'Equipment', charges: 'Charges (kharcha) in the period', assignments: 'Assignment history' }, {
    equipment: [text('equipment', 'Equipment'), text('code', 'Code'), text('type', 'Type'), text('owner', 'Owner'), text('current_site', 'Current site'), money('daily_rate', 'Daily rate', { total: null }),
      money('charges', 'Charges'), count('charge_count', 'Entries'), count('moves', 'Moves'), text('usage_hours', 'Usage hours'), chip('status', 'Status')],
    charges: [text('date', 'Date'), text('equipment', 'Equipment'), site, text('ref', 'Expense no.'), money('amount', 'Amount'), text('basis', 'Site basis')],
    assignments: [text('date', 'Date'), text('equipment', 'Equipment'), text('from_site', 'From'), text('to_site', 'To'), text('reason', 'Reason', { wrap: true })] },
    [['charges', 'Charges in period'], ['equipment_count', 'Equipment', 'count'], ['move_count', 'Moves', 'count'], ['utilisation', 'Utilisation %', 'text']], { tableLinks: ['charges'] }),
  'Daily Progress': base(['activity', 'entries', 'material'], { activity: 'The day at a glance', entries: 'Every kharcha entry of the day', material: 'Material used' },
    { activity: activityRows, entries: entryRows, material: materialRows }, flowTiles, { tableLinks: ['entries'] }),
  'Weekly Summary': base(['by_day', 'activity', 'progress', 'material'], { by_day: 'Day by day', activity: 'The week by type', progress: 'Work programme at week end', material: 'Material used' }, {
    by_day: [text('date', 'Date'), money('income', 'Income'), money('kharcha', 'Kharcha'), money('profit_effect', 'Profit effect'), money('paid_out', 'Paid out'), money('material_used_value', 'Material used')],
    activity: activityRows, progress: progressShort, material: materialRows }, flowTiles),
  'Monthly Review': base(['review', 'families', 'progress', 'sites', 'activity'], { review: 'This month vs previous month', families: 'Kharcha by type', progress: 'Stages this month',
    sites: 'Work programme at month end', activity: 'The month by type' }, { review: lineRows, families: [text('family', 'Kharcha type'), ...lineRows.slice(1)], progress: stageRows,
    sites: progressShort, activity: activityRows }, [['net_profit', 'Net profit (month)'], ['income', 'Income'], ['kharcha', 'Kharcha'], ['previous_net_profit', 'Previous month net profit'],
    ['change', 'Change'], ['net_margin_pct', 'Net margin', 'pct'], ['paid_out', 'Paid out'], ['stages_behind', 'Stages behind', 'count'], ['missing_history_count', 'Needs review', 'count']]),
};
