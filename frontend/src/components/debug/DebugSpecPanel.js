import React, { useState, useCallback } from 'react';

// ═══════════════════════════════════════════════════════════════════
// CS5-S4 — Debug Spec Preview Panel (Simulation + Breakage Guard)
// CS5-S5 — ChangeRequest JSON + Auto Classifier
// Visible ONLY with ?debugSpec=1. No production impact. No deps.
// ═══════════════════════════════════════════════════════════════════

// ── CS5-S5: Canonical keys + enums ──
const CANONICAL_KEYS = new Set([
  'total_bill_value', 'non_supplier_cost', 'other_cost', 'transfer_net_effect',
  'total_cost', 'total_expense', 'gross_received', 'cheque_received',
  'income_from_source', 'status_value', 'transfer_sent', 'transfer_received',
]);
const ALLOWED_SECTIONS = ['company_totals', 'site_table', 'drilldown', 'card', 'filters_ui', 'meta'];
const ACTIONS = ['add', 'remove', 'rename'];
const VERSION_BUMPS = ['none', 'patch', 'minor', 'major'];

function validateChangeRequest(cr) {
  const errors = [];
  if (!cr || typeof cr !== 'object') return { ok: false, errors: ['Not a valid object'] };
  if (!ACTIONS.includes(cr.action)) errors.push(`action must be one of: ${ACTIONS.join(', ')}`);
  if (!cr.field_key || typeof cr.field_key !== 'string' || cr.field_key.trim() === '') errors.push('field_key is required and non-empty');
  else if (!/^[a-z0-9_]+$/.test(cr.field_key)) errors.push('field_key must match [a-z0-9_]+ (no spaces/uppercase)');
  if (!ALLOWED_SECTIONS.includes(cr.section)) errors.push(`section must be one of: ${ALLOWED_SECTIONS.join(', ')}`);
  if (!cr.reason || typeof cr.reason !== 'string' || cr.reason.length < 8) errors.push('reason must be >= 8 characters');
  if (!VERSION_BUMPS.includes(cr.version_bump)) errors.push(`version_bump must be one of: ${VERSION_BUMPS.join(', ')}`);
  return { ok: errors.length === 0, errors };
}

function classifyChangeRequest(cr, effectiveSpec) {
  const specFieldKeys = new Set(
    Array.isArray(effectiveSpec?.fields) ? effectiveSpec.fields.map(f => f?.key).filter(Boolean) : []
  );
  const isCanonical = CANONICAL_KEYS.has(cr.field_key);
  const isInSpec = specFieldKeys.has(cr.field_key);
  const reasons = [];

  if (cr.action === 'remove') {
    if (isCanonical) {
      reasons.push(`Removing canonical key "${cr.field_key}" breaks existing contract`);
      return { level: 'BREAKING', reasons };
    }
    if (isInSpec) {
      reasons.push(`Removing spec key "${cr.field_key}" — verify no UI depends on it`);
      return { level: 'BREAKING', reasons };
    }
    reasons.push(`Removing non-canonical, non-spec key "${cr.field_key}" — safe`);
    return { level: 'SAFE', reasons };
  }

  if (cr.action === 'rename') {
    if (isCanonical || isInSpec) {
      reasons.push(`Renaming field_key "${cr.field_key}" changes identity — breaks existing screens`);
      return { level: 'BREAKING', reasons };
    }
    reasons.push(`Renaming non-canonical key "${cr.field_key}" (display label/icon/order only) — safe`);
    return { level: 'SAFE', reasons };
  }

  if (cr.action === 'add') {
    const reasonLower = (cr.reason || '').toLowerCase();
    const needsBackend = reasonLower.includes('formula') || reasonLower.includes('compute') || reasonLower.includes('redefine') || reasonLower.includes('change how');
    if (needsBackend) {
      reasons.push(`Reason indicates formula/compute change — needs backend contract update`);
      return { level: 'NEEDS_NEW_VERSION', reasons };
    }
    if (cr.version_bump === 'minor' || cr.version_bump === 'major') {
      reasons.push(`version_bump=${cr.version_bump} indicates semantic change — needs new version`);
      return { level: 'NEEDS_NEW_VERSION', reasons };
    }
    if (!isCanonical && !isInSpec && (cr.section === 'company_totals' || cr.section === 'site_table')) {
      reasons.push(`Adding new KPI "${cr.field_key}" to ${cr.section} — not in current API contract, needs backend`);
      return { level: 'NEEDS_NEW_VERSION', reasons };
    }
    if (isCanonical || isInSpec) {
      reasons.push(`Key "${cr.field_key}" already exists in contract — safe to adjust UI metadata`);
      return { level: 'SAFE', reasons };
    }
    if (cr.section === 'card' || cr.section === 'filters_ui' || cr.section === 'meta') {
      reasons.push(`Adding UI-only metadata to ${cr.section} — safe`);
      return { level: 'SAFE', reasons };
    }
    reasons.push(`Adding "${cr.field_key}" to ${cr.section} — not in current contract`);
    return { level: 'NEEDS_NEW_VERSION', reasons };
  }

  return { level: 'INVALID', reasons: ['Unknown action'] };
}

const STEPS = {
  SAFE: [
    'Update registry spec only (bump spec_version patch)',
    'Run CS5-S6 Shadow Render Diff',
    'Run CS5-S7 Regression Pack',
    'Keep flags OFF until all PASS',
  ],
  BREAKING: [
    'STOP: cannot apply to v1',
    'Create v2 plan document',
    'New endpoint + flag default OFF',
    'Rollback plan (1-step revert)',
    'Parity proofs (old vs new)',
    'Golden dataset diff (all totals match)',
    'Staged rollout (X-Client=erp first)',
  ],
  NEEDS_NEW_VERSION: [
    'STOP: New version required (backend contract/formula must change)',
    'Create v2 plan document',
    'New endpoint + flag default OFF',
    'Backend schema/formula change required',
    'Rollback plan (1-step revert)',
    'Parity proofs (old vs new)',
    'Golden dataset diff (all totals match)',
    'Staged rollout (X-Client=erp first)',
  ],
};

// ── CS5-S6: Shadow Compare — Render Plan Builder ──
function buildRenderPlan(spec) {
  const nodes = [];
  if (!spec) return nodes;
  const fields = Array.isArray(spec.fields) ? spec.fields : [];
  const sections = Array.isArray(spec.sections) ? spec.sections : [];
  const sectionFieldMap = {};
  for (const sec of sections) {
    if (sec?.id && Array.isArray(sec.field_keys)) {
      for (const fk of sec.field_keys) sectionFieldMap[fk] = sec.id;
    }
  }
  for (const f of fields) {
    if (!f?.key) continue;
    const vis = f.visibility !== 'hidden';
    const section = sectionFieldMap[f.key] || (f.visibility === 'context' ? 'ui_only' : 'company_totals');
    nodes.push({
      field_key: f.key, section, group: sectionFieldMap[f.key] || null,
      label: f.label_en || null, icon: null, order: typeof f.order === 'number' ? f.order : 9999,
      data_path: section === 'ui_only' ? null : `company_totals.${f.key}`,
      drilldown_key: f.drilldown_key || null, click_rule: f.clickable ? 'drilldown' : null, visible: vis,
    });
    if (section !== 'ui_only') {
      nodes.push({
        field_key: f.key, section: 'site_table', group: 'site_cards',
        label: f.label_en || null, icon: null, order: typeof f.order === 'number' ? f.order : 9999,
        data_path: `site_table[].${f.key}`,
        drilldown_key: f.drilldown_key || null, click_rule: f.clickable ? 'drilldown' : null, visible: vis,
      });
    }
  }
  return nodes;
}

function diffRenderPlans(planA, planB) {
  const mapA = new Map(), mapB = new Map();
  for (const n of planA) mapA.set(`${n.field_key}::${n.section}`, n);
  for (const n of planB) mapB.set(`${n.field_key}::${n.section}`, n);
  const added = [], removed = [], moved = [], reordered = [], labelChanged = [], drilldownChanged = [], pathChanged = [];
  for (const [k, n] of mapB) { if (!mapA.has(k)) added.push(n); }
  for (const [k, n] of mapA) { if (!mapB.has(k)) removed.push(n); }
  for (const [k, nA] of mapA) {
    const nB = mapB.get(k);
    if (!nB) continue;
    if (nA.section !== nB.section || nA.group !== nB.group) moved.push({ field_key: nA.field_key, section: nA.section, from: { section: nA.section, group: nA.group }, to: { section: nB.section, group: nB.group } });
    if (nA.order !== nB.order) reordered.push({ field_key: nA.field_key, section: nA.section, from: nA.order, to: nB.order });
    if (nA.label !== nB.label || nA.icon !== nB.icon) labelChanged.push({ field_key: nA.field_key, section: nA.section, labelFrom: nA.label, labelTo: nB.label });
    if (nA.drilldown_key !== nB.drilldown_key || nA.click_rule !== nB.click_rule) drilldownChanged.push({ field_key: nA.field_key, section: nA.section, from: { dk: nA.drilldown_key, cr: nA.click_rule }, to: { dk: nB.drilldown_key, cr: nB.click_rule } });
    if (nA.data_path !== nB.data_path) pathChanged.push({ field_key: nA.field_key, section: nA.section, from: nA.data_path, to: nB.data_path });
  }
  const removedCanonical = removed.filter(n => CANONICAL_KEYS.has(n.field_key));
  const drilldownCanonical = drilldownChanged.filter(d => CANONICAL_KEYS.has(d.field_key));
  return {
    added, removed, moved, reordered, labelChanged, drilldownChanged, pathChanged,
    impact: { removedCanonical: removedCanonical.length, drilldownChanges: drilldownCanonical.length, moves: moved.length, reorders: reordered.length, labelOnly: labelChanged.length, pathChanges: pathChanged.length, highRisk: removedCanonical.length + drilldownCanonical.length, medRisk: moved.length + reordered.length + pathChanged.length, lowRisk: labelChanged.length },
  };
}

// ── A) Canonical JSON stringify (stable, recursive key sort) ──
function stableStringify(obj) {
  if (obj === null || obj === undefined) return JSON.stringify(obj);
  if (typeof obj !== 'object') return JSON.stringify(obj);
  if (Array.isArray(obj)) return '[' + obj.map(stableStringify).join(',') + ']';
  const keys = Object.keys(obj).sort();
  return '{' + keys.map(k => JSON.stringify(k) + ':' + stableStringify(obj[k])).join(',') + '}';
}

// ── B) SHA-256 hash (WebCrypto, no deps) ──
async function sha256Hex(str) {
  const enc = new TextEncoder().encode(str);
  const buf = await crypto.subtle.digest('SHA-256', enc);
  return 'sha256:' + Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, '0')).join('');
}

async function computeHash(obj) {
  const raw = stableStringify(obj);
  return sha256Hex(raw);
}

// ── C) Spec validator ──
function validateSpecShape(spec) {
  const errors = [];
  if (!spec || typeof spec !== 'object') return { ok: false, errors: ['Spec is not an object'] };
  if (typeof spec.spec_version !== 'string') errors.push('Missing or non-string spec_version');
  if (!spec.card || typeof spec.card !== 'object') errors.push('Missing card object');
  else if (typeof spec.card.title !== 'string') errors.push('card.title must be a string');
  if (!Array.isArray(spec.fields) && (typeof spec.fields !== 'object' || spec.fields === null))
    errors.push('fields must be an array or object');
  if (!Array.isArray(spec.sections) || spec.sections.length < 1) errors.push('sections must be a non-empty array');
  return { ok: errors.length === 0, errors };
}

// ── D) Extract field keys from spec.fields ──
function extractFieldKeys(fields) {
  if (!fields) return [];
  if (Array.isArray(fields)) return fields.map(f => f?.key).filter(Boolean);
  if (typeof fields === 'object') return Object.keys(fields);
  return [];
}

function extractDrilldownKeys(fields) {
  if (!Array.isArray(fields)) return [];
  return fields.map(f => f?.drilldown_key).filter(Boolean);
}

function extractSectionKeys(sections) {
  if (!Array.isArray(sections)) return [];
  return sections.map(s => s?.id).filter(Boolean);
}

// ── D) Diff engine (strict) ──
function flattenPaths(obj, prefix = '') {
  const result = {};
  if (obj === null || obj === undefined || typeof obj !== 'object') {
    result[prefix || '.'] = obj;
    return result;
  }
  if (Array.isArray(obj)) {
    obj.forEach((item, i) => Object.assign(result, flattenPaths(item, `${prefix}[${i}]`)));
    if (obj.length === 0) result[prefix || '.'] = [];
    return result;
  }
  const keys = Object.keys(obj).sort();
  if (keys.length === 0) result[prefix || '.'] = {};
  keys.forEach(k => Object.assign(result, flattenPaths(obj[k], prefix ? `${prefix}.${k}` : k)));
  return result;
}

function diffSpec(oldSpec, newSpec) {
  const oldFlat = flattenPaths(oldSpec);
  const newFlat = flattenPaths(newSpec);
  const allPaths = new Set([...Object.keys(oldFlat), ...Object.keys(newFlat)]);
  const addedPaths = [], removedPaths = [], changedPaths = [];
  for (const p of allPaths) {
    const inOld = p in oldFlat, inNew = p in newFlat;
    if (!inOld && inNew) addedPaths.push(p);
    else if (inOld && !inNew) removedPaths.push(p);
    else if (JSON.stringify(oldFlat[p]) !== JSON.stringify(newFlat[p]))
      changedPaths.push({ path: p, oldValue: oldFlat[p], newValue: newFlat[p] });
  }
  const oldFieldKeys = new Set(extractFieldKeys(oldSpec?.fields));
  const newFieldKeys = new Set(extractFieldKeys(newSpec?.fields));
  const addedFields = [...newFieldKeys].filter(k => !oldFieldKeys.has(k));
  const removedFields = [...oldFieldKeys].filter(k => !newFieldKeys.has(k));
  const oldDrill = new Set(extractDrilldownKeys(oldSpec?.fields));
  const newDrill = new Set(extractDrilldownKeys(newSpec?.fields));
  const addedDrilldownKeys = [...newDrill].filter(k => !oldDrill.has(k));
  const removedDrilldownKeys = [...oldDrill].filter(k => !newDrill.has(k));
  const renamedFieldsHeuristic = [];
  if (removedFields.length > 0 && addedFields.length > 0) {
    for (const rm of removedFields) {
      for (const ad of addedFields) {
        if (rm.length > 3 && ad.length > 3 && (rm.includes(ad.slice(0, 4)) || ad.includes(rm.slice(0, 4))))
          renamedFieldsHeuristic.push({ from: rm, to: ad });
      }
    }
  }
  return { addedPaths, removedPaths, changedPaths, addedFields, removedFields, addedDrilldownKeys, removedDrilldownKeys, renamedFieldsHeuristic };
}

// ── E) Breakage classifier ──
function classifyChange(diff, oldSpec, newSpec) {
  const reasons = [];
  if (diff.removedFields.length > 0)
    reasons.push(`removedFields: ${diff.removedFields.join(', ')}`);
  if (diff.removedDrilldownKeys.length > 0)
    reasons.push(`removedDrilldownKeys: ${diff.removedDrilldownKeys.join(', ')}`);
  const identityChanges = diff.changedPaths.filter(c =>
    c.path.includes('.key') || c.path.includes('.id') || c.path === 'spec_version'
  );
  if (identityChanges.length > 0)
    reasons.push(`identityChanges: ${identityChanges.map(c => c.path).join(', ')}`);
  if (newSpec?.spec_version && oldSpec?.spec_version &&
      newSpec.spec_version !== oldSpec.spec_version &&
      stableStringify(newSpec) === stableStringify(oldSpec))
    reasons.push('spec_version changed but content identical (inconsistent)');
  if (reasons.length > 0) return { level: 'BREAKING', reasons };
  if (diff.addedFields.length > 0 || diff.addedPaths.length > 0 || diff.changedPaths.length > 0)
    return { level: 'SAFE', reasons: ['Only additions or non-identity changes'] };
  return { level: 'SAFE', reasons: ['No changes detected'] };
}

// ── Styles ──
const S = {
  panel: { background: '#0f172a', borderRadius: 12, border: '1px solid #1e293b', overflow: 'hidden', fontFamily: 'ui-monospace, monospace', fontSize: 11, position: 'relative', zIndex: 9999 },
  header: { padding: '10px 14px', background: '#1e293b', display: 'flex', alignItems: 'center', justifyContent: 'space-between', cursor: 'pointer', userSelect: 'none' },
  title: { fontSize: 11, fontWeight: 800, color: '#94a3b8', letterSpacing: '0.08em', textTransform: 'uppercase' },
  body: { padding: '12px 14px', display: 'flex', flexDirection: 'column', gap: 12 },
  section: { background: '#1e293b', borderRadius: 8, padding: '10px 12px' },
  sectionTitle: { fontSize: 9, fontWeight: 800, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 6 },
  row: { display: 'flex', justifyContent: 'space-between', padding: '3px 0', borderBottom: '1px solid rgba(255,255,255,0.04)' },
  label: { color: '#64748b', fontSize: 10 },
  value: { color: '#e2e8f0', fontSize: 10, fontWeight: 600, textAlign: 'right', maxWidth: '60%', wordBreak: 'break-all' },
  textarea: { width: '100%', minHeight: 120, background: '#0f172a', border: '1px solid #334155', borderRadius: 6, color: '#e2e8f0', fontSize: 10, fontFamily: 'ui-monospace, monospace', padding: 8, resize: 'vertical', outline: 'none' },
  btn: (c) => ({ padding: '5px 12px', borderRadius: 6, fontSize: 10, fontWeight: 700, cursor: 'pointer', border: `1px solid ${c}33`, background: `${c}18`, color: c }),
  badge: (level) => {
    const m = { SAFE: ['#059669', '#f0fdf4', '#bbf7d0'], BREAKING: ['#dc2626', '#fff1f2', '#fecaca'], INVALID: ['#d97706', '#fffbeb', '#fde68a'], NEEDS_NEW_VERSION: ['#7c3aed', '#f5f3ff', '#ddd6fe'] };
    const [txt, bg, bdr] = m[level] || m.INVALID;
    return { display: 'inline-block', padding: '2px 10px', borderRadius: 12, fontSize: 10, fontWeight: 900, color: txt, background: bg, border: `1px solid ${bdr}`, letterSpacing: '0.06em' };
  },
};

const Row = ({ label, value, valueColor }) => (
  <div style={S.row}>
    <span style={S.label}>{label}</span>
    <span style={{ ...S.value, ...(valueColor ? { color: valueColor } : {}) }}>{value}</span>
  </div>
);

export default function DebugSpecPanel({ enabled, tenantKey, effectiveSpec, effectiveSource, expected, received, nowIso, responseIdentity }) {
  const [open, setOpen] = useState(true);
  const [simText, setSimText] = useState('');
  const [simResult, setSimResult] = useState(null);
  const [effHash, setEffHash] = useState(null);

  // CS5-S5: ChangeRequest state
  const [crAction, setCrAction] = useState('add');
  const [crFieldKey, setCrFieldKey] = useState('');
  const [crSection, setCrSection] = useState('company_totals');
  const [crReason, setCrReason] = useState('');
  const [crBump, setCrBump] = useState('none');
  const [crGenerated, setCrGenerated] = useState(null);
  const [crPasteText, setCrPasteText] = useState('');
  const [crPasteResult, setCrPasteResult] = useState(null);

  // CS5-S6: Shadow Compare state
  const [shadowSpecB, setShadowSpecB] = useState('');
  const [shadowResult, setShadowResult] = useState(null);

  // Compute effective hash on mount
  React.useEffect(() => {
    if (effectiveSpec) computeHash(effectiveSpec).then(setEffHash);
  }, [effectiveSpec]);

  if (!enabled) return null;

  const handleValidate = async () => {
    try {
      let parsed;
      try { parsed = JSON.parse(simText); } catch (e) {
        setSimResult({ phase: 'parse', ok: false, error: e.message });
        return;
      }
      const v = validateSpecShape(parsed);
      if (!v.ok) {
        setSimResult({ phase: 'validate', ok: false, errors: v.errors, classification: { level: 'INVALID', reasons: v.errors } });
        return;
      }
      const simHash = await computeHash(parsed);
      setSimResult({ phase: 'validated', ok: true, simVersion: parsed.spec_version, simHash, classification: null, diff: null });
    } catch (err) {
      console.error('[DebugSpecPanel] handleValidate error:', err);
      setSimResult({ phase: 'parse', ok: false, error: String(err) });
    }
  };

  const handleDiff = async () => {
    try {
      let parsed;
      try { parsed = JSON.parse(simText); } catch (e) {
        setSimResult({ phase: 'parse', ok: false, error: e.message });
        return;
      }
      const v = validateSpecShape(parsed);
      if (!v.ok) {
        setSimResult({ phase: 'validate', ok: false, errors: v.errors, classification: { level: 'INVALID', reasons: v.errors } });
        return;
      }
      const simHash = await computeHash(parsed);
      const d = diffSpec(effectiveSpec, parsed);
      const cl = classifyChange(d, effectiveSpec, parsed);
      setSimResult({ phase: 'diff', ok: true, simVersion: parsed.spec_version, simHash, diff: d, classification: cl });
    } catch (err) {
      console.error('[DebugSpecPanel] handleDiff error:', err);
      setSimResult({ phase: 'parse', ok: false, error: String(err) });
    }
  };

  const handleClear = () => { setSimText(''); setSimResult(null); };

  // CS5-S5: Generate ChangeRequest JSON
  const handleGenerateCR = () => {
    const cr = { action: crAction, field_key: crFieldKey.trim(), section: crSection, reason: crReason.trim(), version_bump: crBump };
    const v = validateChangeRequest(cr);
    if (!v.ok) { setCrGenerated({ ok: false, errors: v.errors }); return; }
    const cl = classifyChangeRequest(cr, effectiveSpec);
    setCrGenerated({ ok: true, json: cr, classification: cl, steps: STEPS[cl.level] || [] });
  };

  // CS5-S5: Paste + Classify ChangeRequest
  const handlePasteCR = () => {
    try {
      let parsed;
      try { parsed = JSON.parse(crPasteText); } catch (e) { setCrPasteResult({ ok: false, errors: [`JSON parse error: ${e.message}`] }); return; }
      const v = validateChangeRequest(parsed);
      if (!v.ok) { setCrPasteResult({ ok: false, errors: v.errors, classification: { level: 'INVALID', reasons: v.errors } }); return; }
      const cl = classifyChangeRequest(parsed, effectiveSpec);
      setCrPasteResult({ ok: true, json: parsed, classification: cl, steps: STEPS[cl.level] || [] });
    } catch (err) { setCrPasteResult({ ok: false, errors: [String(err)] }); }
  };

  const handleCopyJSON = (obj) => { try { navigator.clipboard.writeText(JSON.stringify(obj, null, 2)); } catch {} };

  // CS5-S6: Shadow Compare handler
  const handleShadowDiff = () => {
    try {
      let specB;
      try { specB = JSON.parse(shadowSpecB); } catch (e) { setShadowResult({ ok: false, error: `JSON parse error: ${e.message}` }); return; }
      const v = validateSpecShape(specB);
      if (!v.ok) { setShadowResult({ ok: false, error: `Invalid spec: ${v.errors.join(', ')}` }); return; }
      const planA = buildRenderPlan(effectiveSpec);
      const planB = buildRenderPlan(specB);
      const diff = diffRenderPlans(planA, planB);
      setShadowResult({ ok: true, planA: planA.length, planB: planB.length, diff, specBVersion: specB.spec_version || 'n/a' });
    } catch (err) { setShadowResult({ ok: false, error: String(err) }); }
  };

  return (
    <div style={S.panel} data-testid="debug-spec-panel">
      {/* Header */}
      <div style={S.header} onClick={() => setOpen(o => !o)}>
        <span style={S.title}>CS5-S4 Spec Governance Panel</span>
        <span style={{ color: '#475569', fontSize: 12 }}>{open ? '\u25BC' : '\u25B6'}</span>
      </div>

      {open && (
        <div style={S.body}>
          {/* A) Identity / Source */}
          <div style={S.section}>
            <p style={S.sectionTitle}>A. Identity / Source</p>
            <Row label="Tenant" value={tenantKey || 'n/a'} />
            <Row label="Effective Source" value={effectiveSource} valueColor={effectiveSource === 'REGISTRY' ? '#059669' : '#d97706'} />
            <Row label="Spec Version" value={effectiveSpec?.spec_version || 'missing'} />
            <Row label="Effective Hash" value={effHash ? effHash.slice(0, 32) + '...' : 'computing...'} />
            <Row label="Expected Version" value={expected?.specVersion || 'n/a'} />
            <Row label="Expected Hash" value={(expected?.baseSpecHash || '').slice(0, 32) + '...'} />
            {received && (
              <>
                <Row label="Received Version" value={received.specVersion || 'n/a'} valueColor={received.specVersion === expected?.specVersion ? '#059669' : '#dc2626'} />
                <Row label="Received Hash" value={(received.baseSpecHash || '').slice(0, 32) + '...'} valueColor={received.baseSpecHash === expected?.baseSpecHash ? '#059669' : '#dc2626'} />
              </>
            )}
            <Row label="Timestamp" value={nowIso()} />
          </div>

          {/* B) Simulation Input */}
          <div style={S.section}>
            <p style={S.sectionTitle}>B. Simulation Input</p>
            <textarea
              style={S.textarea}
              value={simText}
              onChange={e => setSimText(e.target.value)}
              placeholder={'Paste a proposed spec JSON here...\n{\n  "spec_version": "1.1.0",\n  "card": { ... },\n  "fields": [ ... ],\n  "sections": [ ... ]\n}'}
              data-testid="debug-spec-textarea"
            />
            <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
              <button style={S.btn('#0d9488')} onClick={handleValidate} data-testid="debug-spec-validate-btn">Validate</button>
              <button style={S.btn('#7c3aed')} onClick={handleDiff} data-testid="debug-spec-diff-btn">Diff vs Effective</button>
              <button style={S.btn('#64748b')} onClick={handleClear} data-testid="debug-spec-clear-btn">Clear</button>
            </div>
          </div>

          {/* C) Simulation Output */}
          {simResult && (
            <div style={S.section} data-testid="debug-spec-output">
              <p style={S.sectionTitle}>C. Simulation Output</p>
              {!simResult.ok && simResult.phase === 'parse' && (
                <div>
                  <span style={S.badge('INVALID')}>INVALID</span>
                  <p style={{ color: '#f87171', fontSize: 10, marginTop: 6 }}>JSON parse error: {simResult.error}</p>
                </div>
              )}
              {!simResult.ok && simResult.phase === 'validate' && (
                <div>
                  <span style={S.badge('INVALID')}>INVALID</span>
                  {simResult.errors.map((e, i) => <p key={i} style={{ color: '#f87171', fontSize: 10, marginTop: 4 }}>{e}</p>)}
                </div>
              )}
              {simResult.ok && (
                <div>
                  <Row label="Parsed" value="OK" valueColor="#059669" />
                  <Row label="Sim Version" value={simResult.simVersion || 'n/a'} />
                  <Row label="Sim Hash" value={(simResult.simHash || '').slice(0, 32) + '...'} />
                  {simResult.classification && (
                    <div style={{ marginTop: 8 }}>
                      <span style={S.badge(simResult.classification.level)} data-testid="debug-spec-classification">{simResult.classification.level}</span>
                      {simResult.classification.reasons.map((r, i) => (
                        <p key={i} style={{ color: simResult.classification.level === 'BREAKING' ? '#f87171' : '#86efac', fontSize: 10, marginTop: 4 }}>{r}</p>
                      ))}
                    </div>
                  )}
                  {simResult.diff && (
                    <div style={{ marginTop: 10 }}>
                      <p style={{ ...S.sectionTitle, marginBottom: 4 }}>Diff Report</p>
                      <DiffSection title="Added Fields" items={simResult.diff.addedFields} color="#059669" />
                      <DiffSection title="Removed Fields" items={simResult.diff.removedFields} color="#dc2626" />
                      <DiffSection title="Added Drilldown Keys" items={simResult.diff.addedDrilldownKeys} color="#059669" />
                      <DiffSection title="Removed Drilldown Keys" items={simResult.diff.removedDrilldownKeys} color="#dc2626" />
                      {simResult.diff.renamedFieldsHeuristic.length > 0 && (
                        <DiffSection title="Possible Renames" items={simResult.diff.renamedFieldsHeuristic.map(r => `${r.from} -> ${r.to}`)} color="#d97706" />
                      )}
                      <Row label="Total Added Paths" value={String(simResult.diff.addedPaths.length)} valueColor="#059669" />
                      <Row label="Total Removed Paths" value={String(simResult.diff.removedPaths.length)} valueColor="#dc2626" />
                      <Row label="Total Changed Paths" value={String(simResult.diff.changedPaths.length)} valueColor="#d97706" />
                      {simResult.diff.changedPaths.length > 0 && simResult.diff.changedPaths.length <= 20 && (
                        <div style={{ marginTop: 6 }}>
                          {simResult.diff.changedPaths.map((c, i) => (
                            <p key={i} style={{ fontSize: 9, color: '#94a3b8', padding: '2px 0' }}>
                              <span style={{ color: '#d97706' }}>{c.path}</span>: {JSON.stringify(c.oldValue)} {'\u2192'} {JSON.stringify(c.newValue)}
                            </p>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* D) CS5-S5: Generate ChangeRequest */}
          <div style={S.section}>
            <p style={S.sectionTitle}>D. Generate ChangeRequest (CS5-S5)</p>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6 }}>
              <div>
                <label style={{ ...S.label, display: 'block', marginBottom: 2 }}>Action</label>
                <select value={crAction} onChange={e => setCrAction(e.target.value)} style={{ ...S.textarea, minHeight: 'auto', padding: 4 }} data-testid="cr-action">{ACTIONS.map(a => <option key={a} value={a}>{a}</option>)}</select>
              </div>
              <div>
                <label style={{ ...S.label, display: 'block', marginBottom: 2 }}>Section</label>
                <select value={crSection} onChange={e => setCrSection(e.target.value)} style={{ ...S.textarea, minHeight: 'auto', padding: 4 }} data-testid="cr-section">{ALLOWED_SECTIONS.map(s => <option key={s} value={s}>{s}</option>)}</select>
              </div>
              <div>
                <label style={{ ...S.label, display: 'block', marginBottom: 2 }}>Field Key</label>
                <input value={crFieldKey} onChange={e => setCrFieldKey(e.target.value)} placeholder="e.g. total_expense" style={{ ...S.textarea, minHeight: 'auto', padding: 4 }} data-testid="cr-field-key" />
              </div>
              <div>
                <label style={{ ...S.label, display: 'block', marginBottom: 2 }}>Version Bump</label>
                <select value={crBump} onChange={e => setCrBump(e.target.value)} style={{ ...S.textarea, minHeight: 'auto', padding: 4 }} data-testid="cr-bump">{VERSION_BUMPS.map(b => <option key={b} value={b}>{b}</option>)}</select>
              </div>
            </div>
            <div style={{ marginTop: 6 }}>
              <label style={{ ...S.label, display: 'block', marginBottom: 2 }}>Reason (min 8 chars)</label>
              <input value={crReason} onChange={e => setCrReason(e.target.value)} placeholder="e.g. Remove unused KPI from dashboard" style={{ ...S.textarea, minHeight: 'auto', padding: 4, width: '100%' }} data-testid="cr-reason" />
            </div>
            <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
              <button style={S.btn('#0d9488')} onClick={handleGenerateCR} data-testid="cr-generate-btn">Generate JSON</button>
            </div>
            {crGenerated && (
              <div style={{ marginTop: 8 }} data-testid="cr-generated-output">
                {!crGenerated.ok && crGenerated.errors.map((e, i) => <p key={i} style={{ color: '#f87171', fontSize: 10 }}>{e}</p>)}
                {crGenerated.ok && (
                  <>
                    <pre style={{ background: '#0f172a', border: '1px solid #334155', borderRadius: 6, padding: 8, color: '#e2e8f0', fontSize: 9, overflow: 'auto', maxHeight: 120 }}>{JSON.stringify(crGenerated.json, null, 2)}</pre>
                    <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginTop: 6 }}>
                      <button style={S.btn('#0d9488')} onClick={() => handleCopyJSON(crGenerated.json)} data-testid="cr-copy-btn">Copy JSON</button>
                      <span style={S.badge(crGenerated.classification.level)} data-testid="cr-classification">{crGenerated.classification.level}</span>
                    </div>
                    {crGenerated.classification.reasons.map((r, i) => <p key={i} style={{ color: '#94a3b8', fontSize: 9, marginTop: 3 }}>{r}</p>)}
                    <CRSteps steps={crGenerated.steps} level={crGenerated.classification.level} />
                  </>
                )}
              </div>
            )}
          </div>

          {/* E) CS5-S5: Paste & Classify ChangeRequest */}
          <div style={S.section}>
            <p style={S.sectionTitle}>E. Paste & Classify ChangeRequest (CS5-S5)</p>
            <textarea
              style={{ ...S.textarea, minHeight: 80 }}
              value={crPasteText}
              onChange={e => setCrPasteText(e.target.value)}
              placeholder={'Paste a ChangeRequest JSON...\n{"action":"remove","field_key":"total_expense","section":"company_totals","reason":"Remove unused KPI","version_bump":"none"}'}
              data-testid="cr-paste-textarea"
            />
            <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
              <button style={S.btn('#7c3aed')} onClick={handlePasteCR} data-testid="cr-paste-validate-btn">Validate & Classify</button>
              <button style={S.btn('#64748b')} onClick={() => { setCrPasteText(''); setCrPasteResult(null); }}>Clear</button>
            </div>
            {crPasteResult && (
              <div style={{ marginTop: 8 }} data-testid="cr-paste-output">
                {!crPasteResult.ok && crPasteResult.errors.map((e, i) => <p key={i} style={{ color: '#f87171', fontSize: 10 }}>{e}</p>)}
                {crPasteResult.classification && !crPasteResult.ok && <span style={S.badge(crPasteResult.classification.level)} data-testid="cr-paste-classification">{crPasteResult.classification.level}</span>}
                {crPasteResult.ok && (
                  <>
                    <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                      <span style={S.badge(crPasteResult.classification.level)} data-testid="cr-paste-classification">{crPasteResult.classification.level}</span>
                    </div>
                    {crPasteResult.classification.reasons.map((r, i) => <p key={i} style={{ color: '#94a3b8', fontSize: 9, marginTop: 3 }}>{r}</p>)}
                    <CRSteps steps={crPasteResult.steps} level={crPasteResult.classification.level} />
                  </>
                )}
              </div>
            )}
          </div>

          {/* F) CS5-S6: Shadow Compare Mode */}
          <div style={S.section} data-testid="shadow-compare-section">
            <p style={S.sectionTitle}>F. Shadow Compare — Render Diff (CS5-S6)</p>
            {/* Identity: prove same data used */}
            <div style={{ background: '#0f172a', borderRadius: 6, padding: '6px 8px', marginBottom: 8, border: '1px solid #334155' }}>
              <Row label="Tenant" value={tenantKey || 'n/a'} />
              <Row label="Spec A (effective)" value={`${effectiveSource} · ${effectiveSpec?.spec_version || effectiveSpec?.card?.title || 'local'}`} />
              <Row label="Response Version" value={responseIdentity?.version || 'n/a'} />
              <Row label="Response time_ms" value={responseIdentity?.meta?.perf?.time_ms ?? 'n/a'} />
              <Row label="Response db_queries" value={responseIdentity?.meta?.perf?.db_queries ?? 'n/a'} />
              {responseIdentity?.filters && <Row label="Filters Echo" value={JSON.stringify(responseIdentity.filters).slice(0, 60)} />}
            </div>
            <textarea
              style={{ ...S.textarea, minHeight: 80 }}
              value={shadowSpecB}
              onChange={e => setShadowSpecB(e.target.value)}
              placeholder={'Paste proposed Spec B JSON...\n(same schema as registry spec)'}
              data-testid="shadow-spec-b-textarea"
            />
            <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
              <button style={S.btn('#0d9488')} onClick={handleShadowDiff} data-testid="shadow-diff-btn">Build Shadow Diff</button>
              <button style={S.btn('#64748b')} onClick={() => { setShadowSpecB(''); setShadowResult(null); }}>Clear</button>
            </div>
            {shadowResult && !shadowResult.ok && <p style={{ color: '#f87171', fontSize: 10, marginTop: 6 }}>{shadowResult.error}</p>}
            {shadowResult?.ok && <ShadowDiffReport result={shadowResult} />}
          </div>
        </div>
      )}
    </div>
  );
}

function DiffSection({ title, items, color }) {
  if (!items || items.length === 0) return null;
  return (
    <div style={{ marginBottom: 6 }}>
      <p style={{ fontSize: 9, color: '#475569', fontWeight: 700, marginBottom: 2 }}>{title}:</p>
      {items.map((item, i) => (
        <span key={i} style={{ display: 'inline-block', padding: '1px 6px', borderRadius: 4, fontSize: 9, fontWeight: 700, color, background: `${color}15`, border: `1px solid ${color}30`, marginRight: 4, marginBottom: 2 }}>{item}</span>
      ))}
    </div>
  );
}

function CRSteps({ steps, level }) {
  if (!steps || steps.length === 0) return null;
  const col = level === 'SAFE' ? '#059669' : level === 'BREAKING' ? '#dc2626' : '#7c3aed';
  return (
    <div style={{ marginTop: 8, padding: '6px 8px', background: `${col}08`, borderRadius: 6, border: `1px solid ${col}20` }} data-testid="cr-steps">
      <p style={{ fontSize: 8, fontWeight: 800, color: col, textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 4 }}>Required Steps</p>
      {steps.map((s, i) => (
        <p key={i} style={{ fontSize: 9, color: '#94a3b8', padding: '1px 0', display: 'flex', gap: 4 }}>
          <span style={{ color: col, fontWeight: 700, minWidth: 14 }}>{i + 1}.</span>{s}
        </p>
      ))}
    </div>
  );
}


// ── CS5-S6: Shadow Diff Report Component ──
const SDR = {
  cnt: (n, c) => ({ display: 'inline-flex', alignItems: 'center', gap: 4, padding: '2px 8px', borderRadius: 6, fontSize: 10, fontWeight: 800, color: c, background: `${c}12`, border: `1px solid ${c}25`, marginRight: 6, marginBottom: 4 }),
  row: { display: 'flex', justifyContent: 'space-between', padding: '2px 0', borderBottom: '1px solid rgba(255,255,255,0.03)' },
  lbl: { color: '#64748b', fontSize: 9 },
  val: { color: '#e2e8f0', fontSize: 9, fontWeight: 600, textAlign: 'right', maxWidth: '65%', wordBreak: 'break-all' },
  sub: { background: '#0f172a', borderRadius: 6, padding: '6px 8px', marginTop: 6, border: '1px solid #1e293b' },
  subT: { fontSize: 8, fontWeight: 800, color: '#475569', textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: 4 },
  tag: (c) => ({ display: 'inline-block', padding: '1px 6px', borderRadius: 4, fontSize: 8, fontWeight: 700, color: c, background: `${c}15`, border: `1px solid ${c}30`, marginRight: 3, marginBottom: 2 }),
};

function ShadowDiffReport({ result }) {
  const d = result.diff;
  const imp = d.impact;
  return (
    <div style={{ marginTop: 8 }} data-testid="shadow-diff-output">
      {/* Summary counters */}
      <div style={{ marginBottom: 8 }}>
        <span style={SDR.cnt(imp.highRisk, '#dc2626')}>HIGH {imp.highRisk}</span>
        <span style={SDR.cnt(imp.medRisk, '#d97706')}>MED {imp.medRisk}</span>
        <span style={SDR.cnt(imp.lowRisk, '#059669')}>LOW {imp.lowRisk}</span>
        <span style={{ fontSize: 9, color: '#64748b' }}>Plan A: {result.planA} nodes | Plan B: {result.planB} nodes | Spec B: v{result.specBVersion}</span>
      </div>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4, marginBottom: 8 }}>
        <span style={SDR.cnt(d.added.length, '#059669')}>+Added {d.added.length}</span>
        <span style={SDR.cnt(d.removed.length, '#dc2626')}>-Removed {d.removed.length}</span>
        <span style={SDR.cnt(d.moved.length, '#7c3aed')}>Moved {d.moved.length}</span>
        <span style={SDR.cnt(d.reordered.length, '#d97706')}>Reordered {d.reordered.length}</span>
        <span style={SDR.cnt(d.labelChanged.length, '#059669')}>Label/Icon {d.labelChanged.length}</span>
        <span style={SDR.cnt(d.drilldownChanged.length, '#dc2626')}>Drilldown {d.drilldownChanged.length}</span>
        <span style={SDR.cnt(d.pathChanged.length, '#d97706')}>Path {d.pathChanged.length}</span>
      </div>
      {/* Removed Fields */}
      {d.removed.length > 0 && (
        <div style={SDR.sub}>
          <p style={SDR.subT}>Removed Fields {imp.removedCanonical > 0 ? `(${imp.removedCanonical} CANONICAL — BREAKING)` : ''}</p>
          {d.removed.map((n, i) => <span key={i} style={SDR.tag(CANONICAL_KEYS.has(n.field_key) ? '#dc2626' : '#d97706')}>{n.field_key} ({n.section})</span>)}
        </div>
      )}
      {/* Added Fields */}
      {d.added.length > 0 && (
        <div style={SDR.sub}>
          <p style={SDR.subT}>Added Fields</p>
          {d.added.map((n, i) => <span key={i} style={SDR.tag('#059669')}>{n.field_key} ({n.section})</span>)}
        </div>
      )}
      {/* Moves/Reorders */}
      {(d.moved.length > 0 || d.reordered.length > 0) && (
        <div style={SDR.sub}>
          <p style={SDR.subT}>Moves / Reorders</p>
          {d.moved.map((m, i) => <div key={'m' + i} style={SDR.row}><span style={SDR.lbl}>{m.field_key}</span><span style={SDR.val}>{m.from.section}/{m.from.group} → {m.to.section}/{m.to.group}</span></div>)}
          {d.reordered.map((r, i) => <div key={'r' + i} style={SDR.row}><span style={SDR.lbl}>{r.field_key} ({r.section})</span><span style={SDR.val}>order {r.from} → {r.to}</span></div>)}
        </div>
      )}
      {/* Drilldown/Path changes */}
      {(d.drilldownChanged.length > 0 || d.pathChanged.length > 0) && (
        <div style={SDR.sub}>
          <p style={SDR.subT}>Drilldown / Path Changes</p>
          {d.drilldownChanged.map((c, i) => <div key={'d' + i} style={SDR.row}><span style={SDR.lbl}>{c.field_key}</span><span style={{ ...SDR.val, color: CANONICAL_KEYS.has(c.field_key) ? '#dc2626' : '#d97706' }}>dk:{c.from.dk} → {c.to.dk} | cr:{c.from.cr} → {c.to.cr}</span></div>)}
          {d.pathChanged.map((p, i) => <div key={'p' + i} style={SDR.row}><span style={SDR.lbl}>{p.field_key}</span><span style={SDR.val}>{p.from} → {p.to}</span></div>)}
        </div>
      )}
      {/* Label/Icon safe changes */}
      {d.labelChanged.length > 0 && (
        <div style={SDR.sub}>
          <p style={SDR.subT}>Safe Changes (Label/Icon only)</p>
          {d.labelChanged.map((l, i) => <div key={i} style={SDR.row}><span style={SDR.lbl}>{l.field_key} ({l.section})</span><span style={{ ...SDR.val, color: '#059669' }}>"{l.labelFrom}" → "{l.labelTo}"</span></div>)}
        </div>
      )}
    </div>
  );
}
