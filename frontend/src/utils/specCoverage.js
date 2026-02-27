/**
 * CS5-S4 — Spec Coverage Guard
 * Compares spec fields vs actual API response fields.
 * Debug-only. Never throws. Never blocks render.
 */

// ── Safe money coercer (null/undefined/""/NaN → 0.0) ──
export function toMoney(x) {
  if (x === null || x === undefined || x === '') return 0.0;
  const n = typeof x === 'number' ? x : parseFloat(x);
  return isNaN(n) ? 0.0 : n;
}

// ── Extract expected field keys from spec ──
function specFieldKeys(spec) {
  if (!spec?.fields) return [];
  if (Array.isArray(spec.fields)) return spec.fields.map(f => f?.key).filter(Boolean);
  return Object.keys(spec.fields);
}

function specDrilldownKeys(spec) {
  if (!spec?.fields || !Array.isArray(spec.fields)) return [];
  return spec.fields.map(f => f?.drilldown_key).filter(Boolean);
}

// ── Type anomaly detection ──
function detectTypeAnomaly(path, value) {
  if (value === null || value === undefined) return { path, value: String(value), type: typeof value, anomaly: 'null_or_undefined' };
  if (typeof value === 'string' && !isNaN(parseFloat(value))) return { path, value, type: 'string_number', anomaly: 'string_coerced_to_number' };
  if (typeof value === 'number' && !Number.isFinite(value)) return { path, value: String(value), type: typeof value, anomaly: 'non_finite' };
  return null;
}

/**
 * Build a coverage report comparing spec vs API response.
 * @param {object} spec - LOCAL_DEFAULT_SPEC or registry spec
 * @param {object} data - Transformed data { grand_totals, site_table, drilldown_fields, drilldown_base }
 * @param {object} rawMeta - Optional { version, meta: { perf: { time_ms, db_queries } }, filters }
 * @returns {object} Coverage report
 */
export function buildCoverageReport({ spec, data, rawMeta }) {
  try {
    const expectedFields = specFieldKeys(spec);
    const expectedDrilldownKeys = specDrilldownKeys(spec);

    // ── Totals coverage ──
    const totalsObj = data?.grand_totals || {};
    const totalsKeys = new Set(Object.keys(totalsObj));
    const missingTotals = expectedFields.filter(k => !totalsKeys.has(k));
    const extraTotals = [...totalsKeys].filter(k => !expectedFields.includes(k));

    // ── Row coverage (first row) ──
    const rows = data?.site_table || [];
    const row0 = rows[0] || {};
    const rowKeys = new Set(Object.keys(row0));
    const expectedRowFields = [...expectedFields, 'site_id', 'site_name', 'is_office', 'transfer_sent', 'transfer_received', 'counts'];
    const missingRow = expectedRowFields.filter(k => !rowKeys.has(k));
    const extraRow = [...rowKeys].filter(k => !expectedRowFields.includes(k) && k !== 'sl_no');

    // ── Meta coverage ──
    const meta = rawMeta?.meta || {};
    const perf = meta.perf || {};
    const expectedMeta = ['time_ms', 'db_queries'];
    const perfKeys = new Set(Object.keys(perf));
    const missingMeta = expectedMeta.filter(k => !perfKeys.has(k));
    const extraMeta = [...perfKeys].filter(k => !expectedMeta.includes(k));

    // ── Drilldown coverage ──
    const hasDrilldownFields = Array.isArray(data?.drilldown_fields) && data.drilldown_fields.length > 0;
    const hasDrilldownBase = typeof data?.drilldown_base === 'string' && data.drilldown_base.length > 0;

    // ── Type anomalies ──
    const typeAnomalies = [];
    for (const k of expectedFields) {
      const a1 = detectTypeAnomaly(`totals.${k}`, totalsObj[k]);
      if (a1) typeAnomalies.push(a1);
    }
    for (const k of expectedFields) {
      const a2 = detectTypeAnomaly(`row[0].${k}`, row0[k]);
      if (a2) typeAnomalies.push(a2);
    }

    // ── Per-row spot-check (first 2 rows + office row) ──
    const samples = {};
    const spotRows = [
      { label: 'row0', row: rows[0] },
      { label: 'row1', row: rows[1] },
      { label: 'officeRow', row: rows.find(r => r.is_office === true) },
    ];
    for (const { label, row } of spotRows) {
      if (!row) { samples[label] = null; continue; }
      const checks = {};
      for (const k of expectedFields) {
        const v = row[k];
        const present = v !== undefined;
        const numeric = typeof v === 'number';
        const coerced = toMoney(v);
        const hasAnomaly = v === null || v === undefined || (typeof v === 'string' && !isNaN(parseFloat(v)));
        checks[k] = { present, numeric, coerced: coerced.toFixed(2), hasAnomaly };
      }
      samples[label] = { site_name: row.site_name || 'n/a', is_office: row.is_office, checks };
    }

    // ── Overall status ──
    const totalMissing = missingTotals.length + missingRow.length + missingMeta.length;
    const status = totalMissing > 0 || typeAnomalies.length > 0 ? 'WARN' : 'OK';

    return {
      status,
      expected: { totalsFields: expectedFields, rowFields: expectedRowFields, metaFields: expectedMeta, drilldownKeys: expectedDrilldownKeys },
      observed: {
        totalsFields: [...totalsKeys],
        rowFields: [...rowKeys],
        metaFields: [...perfKeys],
        hasDrilldownFields,
        hasDrilldownBase,
        activeSites: totalsObj.active_sites,
        version: rawMeta?.version || 'n/a',
        filtersEcho: rawMeta?.filters || null,
      },
      missing: { totals: missingTotals, row: missingRow, meta: missingMeta },
      extra: { totals: extraTotals, row: extraRow, meta: extraMeta },
      typeAnomalies,
      samples,
      counts: {
        expectedTotals: expectedFields.length,
        observedTotals: totalsKeys.size,
        expectedRow: expectedRowFields.length,
        observedRow: rowKeys.size,
        missingTotal: totalMissing,
        anomalyTotal: typeAnomalies.length,
      },
    };
  } catch (err) {
    return {
      status: 'ERROR',
      error: String(err),
      expected: {}, observed: {}, missing: {}, extra: {},
      typeAnomalies: [], samples: {}, counts: {},
    };
  }
}
