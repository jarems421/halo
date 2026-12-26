/* Halo web client — vanilla JS, no build step. */
'use strict';

const POSITIVE = new Set(['admiration', 'amusement', 'approval', 'caring', 'desire', 'excitement', 'gratitude', 'joy', 'love', 'optimism', 'pride', 'relief']);
const NEGATIVE = new Set(['anger', 'annoyance', 'disappointment', 'disapproval', 'disgust', 'embarrassment', 'fear', 'grief', 'nervousness', 'remorse', 'sadness']);
const TABS = ['read', 'game', 'media', 'science'];
const SETTING_FALLBACK = [
  { id: 'private', label: 'Private' }, { id: 'casual', label: 'Casual' }, { id: 'public', label: 'Public' },
  { id: 'work', label: 'Work' }, { id: 'competitive', label: 'Competitive' },
];
const TRAIT_FALLBACK = [
  { id: 'openness', label: 'Openness', low: 'Concrete', high: 'Exploratory' },
  { id: 'conscientiousness', label: 'Conscientiousness', low: 'Flexible', high: 'Disciplined' },
  { id: 'extraversion', label: 'Extraversion', low: 'Reserved', high: 'Outgoing' },
  { id: 'agreeableness', label: 'Agreeableness', low: 'Competitive', high: 'Accommodating' },
  { id: 'neuroticism', label: 'Neuroticism', low: 'Steady', high: 'Reactive' },
];
const VALUE_FALLBACK = [
  { id: 'care', label: 'Care', hint: 'Protect people from harm.' },
  { id: 'fairness', label: 'Fairness', hint: 'Reciprocity and justice.' },
  { id: 'loyalty', label: 'Loyalty', hint: 'Stand by your group.' },
  { id: 'authority', label: 'Authority', hint: 'Respect roles and duty.' },
  { id: 'sanctity', label: 'Sanctity', hint: 'Dignity and sacred boundaries.' },
  { id: 'liberty', label: 'Liberty', hint: 'Autonomy and consent.' },
];
const ARC_SERIES = [
  { key: 'valence', label: 'Valence', color: '#155e63' },
  { key: 'arousal', label: 'Arousal', color: '#c8922f' },
  { key: 'fun', label: 'Fun', color: '#e8532b' },
  { key: 'tension', label: 'Tension', color: '#5e5a4f' },
  { key: 'frustration', label: 'Frustration', color: '#9a3d4c' },
];
const CHART_REGISTRY = {};
let chartSeq = 0;
let mediaTimer = null;

const state = {
  meta: null,
  metaLoaded: false,
  health: false,
  activeTab: 'read',
  persona: null,
  tuneOpen: false,
  examples: [],
  settings: { read: 'casual', game: 'competitive', media: 'casual' },
  lastRun: { read: null, game: null, media: null },
  read: { text: '', seconds: 0, loading: false, error: null, result: null, activeExample: -1 },
  game: { title: '', selectedPreset: -1, events: [], loading: false, error: null, result: null },
  media: { mode: 'upload', file: null, script: '', loading: false, error: null, result: null, lastAction: 'upload', fileError: null },
  report: null,
  evidence: null,
  scienceLoaded: false,
  scienceLoading: false,
  scienceError: null,
  scienceWarnings: [],
};

/* ============================== Helpers ============================== */

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));
const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
const toNum = (v, fallback = 0) => (Number.isFinite(Number(v)) ? Number(v) : fallback);
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const pct = (v) => Math.round(clamp(toNum(v), 0, 100));
const n1 = (v, d = 2) => (Number.isFinite(Number(v)) ? Number(v).toFixed(d) : '—');
const signed = (v) => { const n = Math.round(toNum(v)); return (n > 0 ? '+' : n < 0 ? '−' : '') + Math.abs(n); };
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
const cap = (s) => { s = String(s ?? ''); return s ? s.charAt(0).toUpperCase() + s.slice(1) : ''; };
const safeUrl = (u) => { try { const url = new URL(String(u)); return (url.protocol === 'http:' || url.protocol === 'https:') ? url.href : '#'; } catch (e) { return '#'; } };
const hostOf = (u) => { try { return new URL(String(u)).hostname.replace(/^www\./, ''); } catch (e) { return ''; } };
const fmtTime = (sec) => { const s = Math.max(0, Math.round(toNum(sec))); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
const fmtDuration = (sec) => { const s = toNum(sec); return s >= 60 ? Math.floor(s / 60) + 'm ' + String(Math.round(s % 60)).padStart(2, '0') + 's' : n1(s, 1) + 's'; };
const initials = (name) => { const parts = String(name || '').trim().split(/\s+/).filter(Boolean); if (!parts.length) return '?'; return (parts[0][0] + (parts.length > 1 ? parts[parts.length - 1][0] : '')).toUpperCase(); };
const shortVersion = (v) => { const m = String(v || '0.1.0').match(/\d+\.\d+/); return m ? 'v' + m[0] : 'v0.1'; };
const toneOf = (label, item = {}) => { if (label === 'neutral') return 'neutral'; if (item.is_positive || POSITIVE.has(label)) return 'pos'; if (item.is_negative || NEGATIVE.has(label)) return 'neg'; return 'amb'; };
const toneClass = (label) => ({ pos: 'tone-pos', neg: 'tone-neg', amb: 'tone-amb', neutral: 'tone-neutral' }[toneOf(label)] || 'tone-amb');
const toneColor = (label) => ({ pos: '#2b7a7f', neg: '#9a3d4c', amb: '#c8922f', neutral: '#989182' }[toneOf(label)] || '#989182');
const sentimentLabel = (label) => ({ pos: 'Positive', neg: 'Negative', amb: 'Ambiguous', neutral: 'Neutral' }[toneOf(label)] || 'Mixed');

function ringArt() {
  return `<svg class="empty-art" viewBox="0 0 360 300" aria-hidden="true"><use href="#halo-emblem"></use></svg>`;
}

function emptyState(title, text, tips = []) {
  return `<div class="empty-state">${ringArt()}<h3>${esc(title)}</h3><p>${esc(text)}</p>${tips.length ? `<div class="empty-tips">${tips.map((t) => `<span class="chip">${esc(t)}</span>`).join('')}</div>` : ''}</div>`;
}

function skeletonHTML(label, progressId = '') {
  return `<div class="skeleton-card" role="status" aria-live="polite">
    <div class="skel-head"><span class="spinner" aria-hidden="true"></span><span ${progressId ? `id="${progressId}"` : ''}>${esc(label)}</span></div>
    <div class="skel skel-big"></div>
    <div class="skel skel-title"></div>
    <div class="skel skel-line"></div>
    <div class="skel skel-line short"></div>
    <div class="skel-row"><div class="skel skel-half"></div><div class="skel skel-half"></div></div>
  </div>`;
}

function errorCard(title, message, retryAction, retryLabel = 'Try again') {
  return `<div class="error-card" role="alert">
    <span class="error-kicker">Request did not complete</span>
    <h3>${esc(title)}</h3>
    <p class="error-msg">${esc(message || 'Something went wrong.')}</p>
    ${retryAction ? `<div class="error-actions"><button type="button" class="btn btn-soft btn-small" data-action="${esc(retryAction)}">${esc(retryLabel)}</button></div>` : ''}
  </div>`;
}

/* ============================== API + chrome ============================== */

async function api(path, options = {}) {
  let res;
  try { res = await fetch(path, options); }
  catch (err) { throw new Error('Cannot reach the Halo API. Check that the server is running, then try again.'); }
  let data = null;
  const ct = res.headers.get('content-type') || '';
  if (ct.includes('json')) { try { data = await res.json(); } catch (e) { data = null; } }
  else { try { const text = await res.text(); if (text) data = { detail: text }; } catch (e) { data = null; } }
  if (!res.ok) {
    let detail = data && data.detail;
    if (Array.isArray(detail)) detail = detail.map((d) => `${(d.loc || []).slice(-1)[0] || 'field'}: ${d.msg || JSON.stringify(d)}`).join('; ');
    else if (detail && typeof detail === 'object') detail = detail.message || JSON.stringify(detail);
    throw new Error(detail || `The server returned ${res.status}.`);
  }
  if (data === null) throw new Error('The server returned an empty response.');
  return data;
}

function setChip(online, text) {
  const chip = $('#status-chip');
  if (!chip) return;
  chip.classList.toggle('is-offline', !online);
  $('#status-text').textContent = text;
  state.health = online;
}
function updateStatusFromMeta() {
  if (state.health) return;
  if (state.metaLoaded && state.meta) setChip(true, shortVersion(state.meta.model?.version) + ' · live');
}
async function pingHealth() {
  try {
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), 4500);
    const res = await fetch('/api/health', { signal: ctrl.signal });
    clearTimeout(t);
    if (!res.ok) throw new Error('offline');
    const data = await res.json();
    setChip(true, shortVersion(data.version || state.meta?.model?.version) + ' · live');
  } catch (e) {
    if (!state.health) setChip(false, 'offline');
  }
}

function showBoot(mode, message) {
  const banner = $('#boot-banner');
  if (!banner) return;
  banner.hidden = false;
  banner.classList.toggle('is-error', mode === 'error');
  $('#boot-text').textContent = message;
  $('#boot-retry').hidden = mode !== 'error';
  const sp = banner.querySelector('.spinner');
  if (sp) sp.hidden = mode === 'error';
}
function hideBoot() { const b = $('#boot-banner'); if (b) b.hidden = true; }

function setTab(tab, opts = {}) {
  if (!TABS.includes(tab)) tab = 'read';
  state.activeTab = tab;
  $$('.tab').forEach((btn) => {
    const on = btn.dataset.tab === tab;
    btn.classList.toggle('is-active', on);
    btn.setAttribute('aria-selected', on ? 'true' : 'false');
    btn.tabIndex = on ? 0 : -1;
  });
  TABS.forEach((t) => { const v = $('#view-' + t); if (v) v.hidden = t !== tab; });
  if (!opts.silent) {
    try { history.replaceState(null, '', '#' + tab); } catch (e) { /* ignore */ }
    if (!opts.noScroll) window.scrollTo({ top: 0, behavior: 'smooth' });
  }
  if (tab === 'science') loadScience();
}

/* ============================== Meta-driven options ============================== */

const traitDefs = () => (state.meta?.trait_meta?.length ? state.meta.trait_meta : TRAIT_FALLBACK);
const valueDefs = () => (state.meta?.value_meta?.length ? state.meta.value_meta : VALUE_FALLBACK);
const lensDefs = () => (state.meta?.lenses?.length ? state.meta.lenses : [{ id: 'descriptive', label: 'Descriptive (no lens)', blurb: '', regulation: '' }]);
const relationshipDefs = () => (state.meta?.relationship_options?.length ? state.meta.relationship_options : [
  { id: 'stranger', label: 'Stranger' }, { id: 'close', label: 'Close other' }, { id: 'ally', label: 'Ally / teammate' },
  { id: 'rival', label: 'Rival' }, { id: 'disliked', label: 'Disliked other' }, { id: 'self', label: 'About the self' },
]);
const settingDefs = () => (state.meta?.setting_options?.length ? state.meta.setting_options : SETTING_FALLBACK);
const presetById = (id) => (state.meta?.persona_presets || []).find((p) => p.id === id) || null;
const currentPreset = () => presetById(state.persona?.preset) || state.meta?.persona_presets?.[0] || { id: state.persona?.preset, name: state.persona?.name, role: '' };
const lensDef = (id) => lensDefs().find((l) => l.id === id) || lensDefs()[0];
const relationLabel = (id) => (relationshipDefs().find((r) => r.id === id) || {}).label || cap(id || 'stranger');
const settingLabel = (id) => (settingDefs().find((s) => s.id === id) || {}).label || cap(id || 'casual');
const labelMeta = (label) => state.meta?.label_meta?.[label] || {};
function optionsHTML(defs, selected) {
  return defs.map((d) => `<option value="${esc(d.id)}"${d.id === selected ? ' selected' : ''}>${esc(d.label || d.id)}</option>`).join('');
}

function clonePreset(p) {
  const out = {
    name: p.name || 'Person', preset: p.id || 'custom',
    traits: {}, values: {},
    expressiveness: Number.isFinite(Number(p.expressiveness)) ? Math.round(Number(p.expressiveness)) : 55,
    lens: p.lens || 'descriptive', relationship: p.relationship || 'stranger', mood: null,
  };
  traitDefs().forEach((t) => { out.traits[t.id] = Math.round(toNum(p.traits?.[t.id], 50)); });
  valueDefs().forEach((v) => { out.values[v.id] = Math.round(toNum(p.values?.[v.id], 50)); });
  return out;
}
function apiPersona() {
  const p = state.persona;
  const out = {
    name: p.name, preset: p.preset, traits: { ...p.traits }, values: { ...p.values },
    expressiveness: Math.round(toNum(p.expressiveness)), lens: p.lens, relationship: p.relationship,
  };
  if (p.mood && Number.isFinite(Number(p.mood.valence)) && Number.isFinite(Number(p.mood.arousal))) {
    out.mood = { valence: Math.round(clamp(Number(p.mood.valence), -100, 100)), arousal: Math.round(clamp(Number(p.mood.arousal), -100, 100)) };
  }
  return out;
}
const personaRunKey = (setting) => JSON.stringify({ p: apiPersona(), s: setting });
const readSignature = () => JSON.stringify({ p: apiPersona(), s: state.settings.read, text: (state.read.text || '').trim(), dt: toNum(state.read.seconds) });
const gameSignature = () => JSON.stringify({
  p: apiPersona(), s: state.settings.game, title: (state.game.title || '').trim(),
  events: state.game.events.map((ev, i) => ({ t: (ev.text || '').trim(), tag: (ev.tag || '').trim(), sec: i === 0 ? 0 : Math.max(0, toNum(ev.seconds)) })),
});
const mediaSignature = (kind) => kind === 'upload'
  ? JSON.stringify({ p: apiPersona(), s: state.settings.media, file: state.media.file ? [state.media.file.name, state.media.file.size] : null })
  : JSON.stringify({ p: apiPersona(), s: state.settings.media, text: (state.media.script || '').trim() });

/* ============================== Persona controls ============================== */

function sliderRow({ id, label, group, key, value, min = 0, max = 100, mood = false }) {
  const v = Math.round(toNum(value));
  const p = ((v - min) / (max - min)) * 100;
  return `<label class="slider-row" for="${esc(id)}">
    <span class="slider-name">${esc(label)}</span>
    <input class="slider${mood ? ' is-mood' : ''}" id="${esc(id)}" type="range" min="${min}" max="${max}" step="1" value="${v}" style="--pct:${p.toFixed(1)}%" data-persona-range data-group="${esc(group)}" data-key="${esc(key)}">
    <output class="slider-val" for="${esc(id)}">${v}</output>
  </label>`;
}

function personaBarHTML(prefix) {
  const p = state.persona;
  const presets = state.meta.persona_presets || [];
  const cards = presets.map((pre, i) => {
    const active = pre.id === p.preset;
    return `<button type="button" class="persona-card${active ? ' is-active' : ''}" role="radio" aria-checked="${active}" data-action="preset" data-preset="${esc(pre.id)}">
      <span class="avatar tone-${i % 6}" aria-hidden="true">${esc(initials(pre.name))}</span>
      <span class="persona-card-text"><strong>${esc(pre.name)}</strong><span>${esc(pre.role || 'Profile')}</span></span>
      <span class="check-dot" aria-hidden="true"></span>
    </button>`;
  }).join('');

  const traitSliders = traitDefs().map((t) => sliderRow({ id: `${prefix}-trait-${t.id}`, label: t.label || cap(t.id), group: 'traits', key: t.id, value: p.traits[t.id] })).join('');
  const valueSliders = valueDefs().map((v) => sliderRow({ id: `${prefix}-value-${v.id}`, label: v.label || cap(v.id), group: 'values', key: v.id, value: p.values[v.id] })).join('');
  const expr = sliderRow({ id: `${prefix}-expressiveness`, label: 'Expressiveness', group: 'expressiveness', key: 'expressiveness', value: p.expressiveness });
  const mood = p.mood && Number.isFinite(Number(p.mood.valence)) ? p.mood : null;
  const moodValence = sliderRow({ id: `${prefix}-mood-valence`, label: 'Valence', group: 'mood', key: 'valence', value: mood ? mood.valence : 0, min: -100, max: 100, mood: true });
  const moodArousal = sliderRow({ id: `${prefix}-mood-arousal`, label: 'Arousal', group: 'mood', key: 'arousal', value: mood ? mood.arousal : 0, min: -100, max: 100, mood: true });
  const summary = `${p.name} · ${lensDef(p.lens).label} · ${relationLabel(p.relationship)} · ${mood ? 'mood set' : 'trait baseline'}`;

  return `<div class="persona-head">
      <div><p class="eyebrow">Who is feeling?</p><h2 class="persona-title">Choose a synthetic person</h2></div>
      <p class="persona-note">A simulated response shaped by traits, values, mood and setting. Not a diagnosis.</p>
    </div>
    <div class="persona-presets" role="radiogroup" aria-label="Persona presets">${cards}</div>
    <details class="tune"${state.tuneOpen ? ' open' : ''}>
      <summary>
        <span class="tune-title">Tune this person</span>
        <span class="tune-summary">${esc(summary)}</span>
        <svg class="tune-chevron" viewBox="0 0 14 14" aria-hidden="true"><path d="M3 5.2 7 9.2l4-4" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>
      </summary>
      <div class="tune-body">
        <div class="tune-col">
          <div class="tune-col-head"><span class="mini-label">Big Five traits</span><span class="mini-label">0 — 100</span></div>
          ${traitSliders}
        </div>
        <div class="tune-col">
          <div class="tune-col-head"><span class="mini-label">Moral concerns</span><span class="mini-label">Strength</span></div>
          ${valueSliders}
        </div>
        <div class="tune-col">
          <div class="tune-col-head"><span class="mini-label">Voice &amp; lens</span></div>
          ${expr}
          <div class="field-row" style="margin-top:9px">
            <label class="field"><span>Lens</span><select class="select" data-persona-select="lens">${optionsHTML(lensDefs(), p.lens)}</select></label>
            <label class="field"><span>Relationship</span><select class="select" data-persona-select="relationship">${optionsHTML(relationshipDefs(), p.relationship)}</select></label>
          </div>
          <div class="tune-sub"><span class="mini-label">Starting mood <span style="text-transform:none;letter-spacing:0">· optional</span></span>${mood ? `<button type="button" class="text-btn" data-action="reset-mood">Use trait baseline</button>` : `<span class="mini-label" style="text-transform:none;letter-spacing:0">trait baseline</span>`}</div>
          ${moodValence}
          ${moodArousal}
          <div class="tune-foot">
            <button type="button" class="text-btn" data-action="reset-person">Reset ${esc(p.name)} to preset defaults</button>
          </div>
        </div>
      </div>
    </details>`;
}

function renderPersonaBars() {
  if (!state.metaLoaded) return;
  ['read', 'game', 'media'].forEach((prefix) => { const el = $('#persona-' + prefix); if (el) el.innerHTML = personaBarHTML(prefix); });
  refreshStale();
}
function updateTuneSummaries() {
  if (!state.persona) return;
  const p = state.persona;
  const mood = p.mood && Number.isFinite(Number(p.mood.valence));
  const text = `${p.name} · ${lensDef(p.lens).label} · ${relationLabel(p.relationship)} · ${mood ? 'mood set' : 'trait baseline'}`;
  $$('.tune-summary').forEach((el) => { el.textContent = text; });
}
function selectPreset(id) {
  const pre = presetById(id);
  if (!pre) return;
  state.persona = clonePreset(pre);
  renderPersonaBars();
}
function carryMoodFromRead() {
  const ma = state.read.result?.person_response?.mood_after;
  if (!ma) return;
  state.persona.mood = { valence: Math.round(clamp(toNum(ma.valence), -100, 100)), arousal: Math.round(clamp(toNum(ma.arousal), -100, 100)) };
  renderPersonaBars();
  const btn = $('[data-action="carry-mood"]');
  if (btn) { btn.textContent = 'Mood carried into ' + state.persona.name; btn.disabled = true; }
}

function refreshStale() {
  if (!state.metaLoaded) return;
  const checks = [
    ['#read-stale', state.read.result, state.read.loading, state.lastRun.read, readSignature()],
    ['#game-stale', state.game.result, state.game.loading, state.lastRun.game, gameSignature()],
  ];
  checks.forEach(([sel, result, loading, last, current]) => {
    const el = $(sel); if (!el) return;
    el.hidden = !(result && !loading && last && last !== current);
  });
  const ms = $('#media-stale');
  if (ms) {
    const result = state.media.result;
    let sig = null;
    if (result) sig = mediaSignature(result.kind === 'upload' ? 'upload' : 'script');
    ms.hidden = !(result && !state.media.loading && state.lastRun.media && sig !== state.lastRun.media);
  }
}

/* ============================== Meta loading + static controls ============================== */

function fillSettingSelect(id, selected) {
  const el = $(id); if (!el) return;
  const defs = settingDefs();
  const val = defs.some((d) => d.id === selected) ? selected : defs[0].id;
  el.innerHTML = optionsHTML(defs, val);
  el.value = val;
}

function initStaticControls() {
  fillSettingSelect('#read-setting', state.settings.read);
  fillSettingSelect('#game-setting', state.settings.game);
  fillSettingSelect('#media-setting', state.settings.media);
  const readEl = $('#read-text');
  if (readEl) readEl.value = state.read.text || '';
  updateReadCount();
  const scriptEl = $('#media-script');
  if (scriptEl) scriptEl.value = state.media.script || '';
  updateScriptCount();
  syncRunButtons();
}

function updateReadCount() {
  const el = $('#read-count'); if (el) el.textContent = `${(state.read.text || '').length} / 2000`;
}
function updateScriptCount() {
  const el = $('#media-script-count'); if (el) el.textContent = `${(state.media.script || '').length} / 8000`;
}

function syncRunButtons() {
  const loading = { '#read-run': state.read.loading, '#game-run': state.game.loading, '#media-run': state.media.loading, '#script-run': state.media.loading };
  const disabled = { '#read-run': state.read.loading, '#game-run': state.game.loading, '#media-run': state.media.loading || !state.media.file, '#script-run': state.media.loading || !(state.media.script || '').trim() };
  Object.keys(disabled).forEach((sel) => {
    const b = $(sel); if (!b) return;
    b.disabled = !!disabled[sel];
    b.classList.toggle('is-busy', !!loading[sel]);
  });
}

function renderExamples() {
  const wrap = $('#read-examples'); if (!wrap) return;
  const exs = state.examples;
  if (!exs.length) { wrap.innerHTML = '<span class="mini-label">No examples in this build</span>'; return; }
  wrap.innerHTML = exs.map((ex, i) => `<button type="button" class="example-chip${state.read.activeExample === i ? ' is-active' : ''}" data-action="stimulus-example" data-index="${i}">${esc(ex.title || `Example ${i + 1}`)}</button>`).join('');
}

function selectStimulusExample(index, opts = {}) {
  const ex = state.examples[index]; if (!ex) return;
  state.read.activeExample = index;
  state.read.text = ex.text || '';
  state.read.seconds = 0;
  if (ex.persona && presetById(ex.persona)) state.persona = clonePreset(presetById(ex.persona));
  if (ex.setting) {
    const defs = settingDefs();
    state.settings.read = defs.some((d) => d.id === ex.setting) ? ex.setting : defs[0].id;
  }
  const ta = $('#read-text'); if (ta) ta.value = state.read.text;
  const sec = $('#read-seconds'); if (sec) sec.value = '0';
  const sel = $('#read-setting'); if (sel) sel.value = state.settings.read;
  updateReadCount(); renderExamples(); renderPersonaBars();
  if (opts.run) runRead(); else { syncRunButtons(); renderReadResults(); refreshStale(); }
}

/* ============================== Read results ============================== */

function bipolarRow(label, value) {
  const v = clamp(toNum(value), -100, 100);
  const half = Math.abs(v) / 2;
  const side = v >= 0 ? 'pos' : 'neg';
  const posStyle = v >= 0 ? `left:50%;width:${half.toFixed(1)}%` : `right:50%;width:${half.toFixed(1)}%`;
  return `<div class="vad-row"><span class="vad-label">${esc(label)}</span><div class="bipolar-track"><span class="bipolar-mid"></span><span class="bipolar-fill ${side}" style="${posStyle}"></span></div><span class="vad-val">${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(Math.round(v))}</span></div>`;
}

function probRowHTML(item, thresholds = {}) {
  const label = item.label || 'neutral';
  const prob = clamp(toNum(item.probability), 0, 1);
  const detected = !!item.detected;
  const th = thresholds[label];
  const hasTh = Number.isFinite(Number(th));
  const thPos = hasTh ? clamp(Number(th) * 100, 0, 100) : null;
  return `<div class="prob-row${detected ? ' is-detected' : ''}">
    <div class="prob-head"><span class="prob-name"><i class="detect-dot" aria-hidden="true"></i>${esc(cap(label))}</span><span class="prob-val">${Math.round(prob * 100)}%</span></div>
    <div class="prob-track"><span class="prob-fill ${toneClass(label)}" style="width:${(prob * 100).toFixed(1)}%"></span>${thPos !== null ? `<span class="prob-threshold" style="left:${thPos.toFixed(1)}%" title="Call threshold ${Math.round(thPos)}%"></span>` : ''}</div>
  </div>`;
}

function appraisalRowHTML(d, toneSeed = 0) {
  const val = pct(d.value);
  const tone = toneSeed === 0 ? '' : toneSeed === 1 ? ' tone-b' : ' tone-c';
  return `<div class="appraisal-row"><span class="appraisal-name">${esc(d.label || cap(d.id || ''))}</span><div class="appraisal-track"><span class="appraisal-fill${tone}" style="width:${val}%"></span></div><span class="appraisal-val">${val}</span></div>`;
}

function feltRowsHTML(felt, name) {
  if (!Array.isArray(felt) || !felt.length || (felt.length === 1 && felt[0].label === 'neutral')) {
    return `<p class="felt-empty">No strong emotion surfaced. ${esc(name || 'This person')}'s response stays close to neutral.</p>`;
  }
  return `<div class="felt-list">${felt.slice(0, 6).map((f) => {
    const label = f.label || 'neutral';
    const val = pct(f.intensity);
    return `<div class="felt-row"><div class="felt-head"><span class="felt-name">${esc(cap(label))}<small>felt</small></span><span class="felt-val">${val} / 100</span></div><div class="felt-track"><span class="felt-fill" style="width:${val}%"></span></div></div>`;
  }).join('')}</div>`;
}

function buildReadHTML(data) {
  const tr = data.text_read || {};
  const top = Array.isArray(tr.top) ? tr.top : [];
  const domLabel = tr.dominant || top[0]?.label || 'neutral';
  const dom = top.find((t) => t.label === domLabel) || top[0] || { label: domLabel, probability: tr.dominant_probability || 0, detected: false };
  const domProb = clamp(toNum(tr.dominant_probability, toNum(dom.probability, 0)), 0, 1);
  const blurb = dom.blurb || labelMeta(domLabel).blurb || 'No description available.';
  const detectedCount = Array.isArray(tr.detected) ? tr.detected.length : 0;
  const vad = tr.core_affect || {};
  const sent = sentimentLabel(domLabel);
  const app = data.appraisal || {};
  const dims = Array.isArray(app.dimensions) ? app.dimensions : [];
  let highlights = Array.isArray(app.highlights) && app.highlights.length ? app.highlights : [...dims].sort((a, b) => Math.abs(toNum(b.value) - 50) - Math.abs(toNum(a.value) - 50)).slice(0, 6);
  const obj = data.object || {};
  const pr = data.person_response || {};
  const felt = Array.isArray(pr.felt) ? pr.felt : [];
  const expressed = Array.isArray(pr.expressed) ? pr.expressed : [];
  const reflective = pr.reflective || null;
  const lens = pr.lens || lensDef(state.persona?.lens || 'descriptive');
  const personaName = pr.name || state.persona?.name || 'Person';
  const pRole = currentPreset()?.role || '';
  const settingTxt = settingLabel(state.settings.read);
  const style = tr.style || {};
  const cues = Array.isArray(tr.surface_cues) ? tr.surface_cues : [];
  const alts = Array.isArray(tr.alternatives) ? tr.alternatives : [];
  const thresholds = tr.thresholds || {};

  const hero = `<section class="read-hero">
    <div>
      <p class="emotion-kicker">Halo reads <span class="sent-tag">${esc(sent)}</span></p>
      <h2 class="emotion-title">${esc(cap(domLabel))}</h2>
      <p class="read-hero-blurb">${esc(blurb)}</p>
      <div class="conf-line"><span class="confidence-badge"><i></i>${Math.round(domProb * 100)}% probability</span><span class="conf-help">${detectedCount} label${detectedCount === 1 ? '' : 's'} crossed ${detectedCount === 1 ? 'its' : 'their'} call threshold</span></div>
    </div>
    <div class="read-hero-side">
      <div class="hero-number"><span class="huge-number">${Math.round(domProb * 100)}</span><span class="huge-unit">/100<br>presence</span></div>
      <div class="hero-vad" aria-label="Core affect">${bipolarRow('Valence', vad.valence)}${bipolarRow('Arousal', vad.arousal)}${bipolarRow('Dominance', vad.dominance)}</div>
    </div>
  </section>`;

  const profile = `<div class="panel">
    <div class="panel-head"><h3>Emotion profile</h3><span class="mini-label">28 labels · multi-label</span></div>
    <div class="prob-list">${top.length ? top.slice(0, 8).map((t) => probRowHTML(t, thresholds)).join('') : '<p class="felt-empty">No emotion probabilities returned.</p>'}</div>
    <p class="panel-foot">Dots mark labels above their calibrated call threshold; the tick on each bar shows that threshold. Probabilities are independent, not a softmax.</p>
  </div>`;

  const pm = Math.max(0, toNum(tr.positive_mass));
  const nm = Math.max(0, toNum(tr.negative_mass));
  const totalMass = pm + nm;
  const posW = totalMass > 0 ? (pm / totalMass) * 100 : 0;
  const negW = totalMass > 0 ? (nm / totalMass) * 100 : 0;
  const amb = pct(toNum(tr.ambivalence) * 100);
  const mixed = !!tr.mixed;
  const mixedPanel = `<div class="panel">
    <div class="panel-head"><h3>Mixed feelings</h3><span class="mini-label">Ambivalence index</span></div>
    <div class="big-metric">${amb}<small>/ 100</small></div>
    <div class="split-bar" aria-hidden="true"><span class="split-pos" style="width:${posW.toFixed(1)}%"></span><span class="split-neg" style="width:${negW.toFixed(1)}%"></span></div>
    <div class="split-legend"><span><i class="dot teal"></i>Positive mass ${Math.round(pm * 100)}%</span><span><i class="dot berry"></i>Negative mass ${Math.round(nm * 100)}%</span></div>
    <div class="chip-row" style="margin-top:10px"><span class="chip ${mixed ? 'chip-saffron' : ''}">${mixed ? 'Mixed channels active' : 'Mostly one channel'}</span><span class="chip">Uncertainty ${pct(toNum(tr.uncertainty) * 100)}%</span></div>
    <p class="panel-foot">${mixed ? 'Positive and negative channels are both active. Treat the read as a blend, not one note.' : 'One channel carries most of the read. Ambivalence rises when both channels carry weight.'}</p>
  </div>`;

  const cuesPanel = `<div class="panel">
    <div class="panel-head"><h3>Cues &amp; alternatives</h3><span class="mini-label">Surface evidence</span></div>
    <div class="chip-row" style="margin-bottom:9px">${alts.length ? alts.slice(0, 4).map((a) => `<span class="chip chip-teal">${esc(cap(a.label))} ${Math.round(clamp(toNum(a.probability), 0, 1) * 100)}%</span>`).join('') : '<span class="chip">No close alternatives</span>'}</div>
    <div class="chip-row">${cues.length ? cues.slice(0, 8).map((c) => `<span class="chip mono">${esc(c)}</span>`).join('') : '<span class="chip">No keyword cues — the read comes from learned patterns</span>'}</div>
    <div class="micro-stats">
      <div class="micro-stat"><strong>${Number.isFinite(Number(style.intensity_cue)) ? Math.round(Number(style.intensity_cue) * 100) + '%' : '—'}</strong><span>Intensity cue</span></div>
      <div class="micro-stat"><strong>${Number.isFinite(Number(style.words)) ? Math.round(Number(style.words)) : '—'}</strong><span>Words</span></div>
      <div class="micro-stat"><strong>${Number.isFinite(Number(style.social_cues)) ? Math.round(Number(style.social_cues)) : '—'}</strong><span>Social cues</span></div>
    </div>
    <p class="panel-foot">Surface cues are keywords and punctuation. They are supporting evidence, not the whole model.</p>
  </div>`;

  const appraisalPanel = `<div class="panel">
    <div class="panel-head"><h3>Appraisal</h3><span class="mini-label">${dims.length || 21} dimensions · crowd-enVENT head</span></div>
    ${highlights.length ? `<div class="appraisal-list highlights">${highlights.slice(0, 8).map((d, i) => appraisalRowHTML(d, i % 3)).join('')}</div>` : '<p class="felt-empty">Appraisal output was not returned.</p>'}
    ${dims.length ? `<details class="details-block"><summary><span>All ${dims.length} dimensions</span></summary><div class="appraisal-all-grid">${dims.map((d) => `<div class="appraisal-mini"><div class="appraisal-mini-head"><span>${esc(d.label || cap(d.id || ''))}</span><b>${pct(d.value)}</b></div><div class="appraisal-mini-track"><span class="appraisal-mini-fill" style="width:${pct(d.value)}%"></span></div></div>`).join('')}</div></details>` : ''}
    <p class="panel-foot">${esc(app.source || 'Appraisal estimates from text.')} Values are 0–100 normalized from the corpus's 1–5 scale.</p>
  </div>`;

  const certainty = Number.isFinite(Number(obj.certainty)) ? `${Math.round(Number(obj.certainty))}%${obj.certainty_label ? ' · ' + obj.certainty_label : ''}` : '—';
  const objectPanel = `<div class="panel">
    <div class="panel-head"><h3>Object &amp; frame</h3><span class="mini-label">Surface heuristic</span></div>
    <div class="fact-grid">
      <div class="fact-box"><span>Target</span><strong>${esc(obj.target || 'unknown')}</strong></div>
      <div class="fact-box"><span>Agent</span><strong>${esc(obj.agent || 'unknown')}</strong></div>
      <div class="fact-box"><span>Framing</span><strong>${esc(obj.framing || 'unknown')}</strong></div>
      <div class="fact-box"><span>Temporal focus</span><strong>${esc(obj.temporal_focus || 'unknown')}</strong></div>
    </div>
    <div class="value-tags"><span class="chip chip-saffron">Certainty ${esc(certainty)}</span></div>
    <p class="panel-foot">${esc(obj.note || 'Rough surface-cue heuristic, not a semantic parse.')}</p>
  </div>`;

  const expressedList = expressed.length
    ? `<div class="expressed-list">${expressed.slice(0, 4).map((x) => `<div class="expressed-row"><span class="expressed-name">${esc(x.label || 'neutral')}</span><div class="expressed-track"><span class="expressed-fill" style="width:${pct(x.intensity)}%"></span></div><span class="expressed-val">${pct(x.intensity)}</span></div>`).join('')}</div>`
    : '<p class="felt-empty">Nothing is estimated as shown.</p>';
  const feltI = pct(pr.intensity);
  const shownI = pct(pr.expressed_intensity);
  const supp = pr.suppression === undefined ? null : pct(pr.suppression);
  const suppText = supp === null ? '' : supp >= 35 ? 'Holds back a large share of the felt signal' : supp >= 15 ? 'Tempers the display' : 'Shows most of what is felt';
  const dualCompare = pr.dominant ? `<div class="dual-compare">
      <div class="dual-head"><strong>${esc(cap(pr.dominant))}</strong><span class="mini-label">Felt vs shown</span></div>
      <div class="dual-row"><span>Felt</span><div class="dual-track"><span class="dual-fill felt" style="width:${feltI}%"></span></div><span class="dual-val">${feltI}</span></div>
      <div class="dual-row"><span>Shown</span><div class="dual-track"><span class="dual-fill shown" style="width:${shownI}%"></span></div><span class="dual-val">${shownI}</span></div>
      ${supp !== null ? `<div class="suppression-tag"><span aria-hidden="true">◐</span><span><b>${supp}%</b> held back · ${suppText}</span></div>` : ''}
    </div>` : '';
  const action = pr.action_tendency || labelMeta(pr.dominant || domLabel).action || '';

  const valuesTags = [];
  if (reflective) {
    (Array.isArray(reflective.served_values) ? reflective.served_values : []).slice(0, 4).forEach((v) => {
      valuesTags.push(`<span class="value-tag">${esc(v.label || cap(v.id || ''))}${v.weight !== undefined ? ` <b>${Math.round(toNum(v.weight))}</b>` : ''}</span>`);
    });
    (Array.isArray(reflective.conflicted_values) ? reflective.conflicted_values : []).slice(0, 4).forEach((v) => {
      valuesTags.push(`<span class="value-tag conflict">${esc(v.label || cap(v.id || ''))}${v.weight !== undefined ? ` <b>${Math.round(toNum(v.weight))}</b>` : ''}</span>`);
    });
  }
  const reflectivePanel = reflective ? `<div class="panel reflective-card">
    <div class="reflective-top">
      <div><p class="eyebrow">Reflective evaluation</p><h3>${esc(reflective.label || cap(reflective.stance || 'Neutral'))}<span class="stance-pill stance-${esc(reflective.stance || 'neutral')}">${esc(cap(reflective.stance || 'neutral'))}</span></h3></div>
      <div class="fit-wrap"><span class="mini-label">Fit with values</span><span class="fit-meter"><span class="fit-fill" style="width:${pct(reflective.fit)}%"></span></span><strong>${pct(reflective.fit)}</strong></div>
    </div>
    ${reflective.recalcitrant ? '<div class="recal-badge">Recalcitrant · feels it, does not fully endorse it</div>' : ''}
    <p class="reflective-note">${esc(reflective.note || '')}</p>
    ${valuesTags.length ? `<div class="value-tags"><span class="value-tag-label">Values in play</span>${valuesTags.join('')}</div>` : ''}
    <div class="regulation-line"><span class="mini-label">${esc(lens.label || 'Lens')}</span><p>${esc(reflective.regulation || lens.regulation || 'No reflective lens applied.')}</p></div>
  </div>` : '';

  const mb = pr.mood_before || {}; const ma = pr.mood_after || {};
  const hasMood = Number.isFinite(Number(mb.valence)) || Number.isFinite(Number(ma.valence));
  const dv = toNum(ma.valence) - toNum(mb.valence);
  const da = toNum(ma.arousal) - toNum(mb.arousal);
  const moodStrip = hasMood ? `<div class="mood-strip">
    <div class="mood-card"><span class="mini-label">Mood before</span><strong>${esc(cap(mb.label || 'steady'))}</strong><span class="mood-nums">V ${signed(mb.valence)} · A ${signed(mb.arousal)}</span></div>
    <div class="mood-arrow" aria-hidden="true">→</div>
    <div class="mood-card is-after">
      <span class="mini-label">Mood after</span>
      <div class="mood-after-wrap"><strong>${esc(cap(ma.label || 'steady'))}</strong>${Number.isFinite(Number(ma.valence)) ? `<button type="button" class="btn btn-soft btn-small" data-action="carry-mood">Carry this mood →</button>` : ''}</div>
      <span class="mood-nums">V ${signed(ma.valence)} · A ${signed(ma.arousal)}</span>
      <div class="mood-delta"><span class="chip">ΔV ${signed(dv)}</span><span class="chip">ΔA ${signed(da)}</span></div>
    </div>
  </div>` : '';

  const meta = data.meta || {};
  const metaLine = `<div class="result-meta"><span>${esc(data.model || 'Halo')}</span>${Number.isFinite(Number(meta.latency_ms)) ? `<span>${Math.round(Number(meta.latency_ms))} ms</span>` : ''}<span>read · ${esc(settingTxt)}</span><span>estimates, not mind-reading</span></div>`;

  return `${hero}${profile}<div class="panel-grid">${mixedPanel}${cuesPanel}</div><div class="panel-grid">${appraisalPanel}${objectPanel}</div>
    <section class="person-section">
      <div class="section-head"><div><p class="eyebrow">Synthetic person</p><h2>${esc(personaName)} feels it</h2></div><p class="section-aside">${esc(pRole)} · ${esc(lens.label || 'Lens')} · ${esc(settingTxt)} display rules</p></div>
      <div class="panel-grid">
        <div class="panel"><div class="panel-head"><h3>Felt response</h3><span class="mini-label">Intensity 0–100</span></div>${feltRowsHTML(felt, personaName)}</div>
        <div class="panel"><div class="panel-head"><h3>Shown response</h3><span class="mini-label">After display rules</span></div>${expressedList}${dualCompare}${action ? `<p class="action-line"><span>Pull</span>${esc(action)}</p>` : ''}</div>
      </div>
      ${reflectivePanel}
      ${moodStrip}
    </section>${metaLine}`;
}

function renderReadResults() {
  const box = $('#read-results'); if (!box) return;
  if (state.read.loading) { box.innerHTML = skeletonHTML('Reading emotion, appraisal and the person response…'); return; }
  if (state.read.error) { box.innerHTML = errorCard('Halo could not read this moment.', state.read.error, 'run-read', 'Try reading again'); return; }
  if (!state.read.result) {
    box.innerHTML = emptyState('A moment, please.', 'Type a line, a joke, a game beat, or an insult. Halo reads what the text expresses, then simulates how the selected person would feel it.', ['28 emotion labels', '21 appraisal dims', 'Felt vs shown', 'Mood carryover']);
    return;
  }
  box.innerHTML = buildReadHTML(state.read.result);
}

async function runRead() {
  if (!state.metaLoaded) { setTab('read'); return; }
  const ta = $('#read-text');
  if (ta) state.read.text = ta.value;
  const text = (state.read.text || '').trim();
  if (!text) {
    state.read.error = 'Write a moment first — even a few words will do.';
    state.read.result = null;
    state.read.loading = false;
    renderReadResults(); syncRunButtons(); refreshStale();
    if (ta) ta.focus();
    return;
  }
  const secEl = $('#read-seconds');
  const seconds = clamp(Math.round(toNum(secEl?.value, state.read.seconds)), 0, 86400);
  state.read.seconds = seconds;
  state.read.error = null;
  state.read.loading = true;
  state.lastRun.read = readSignature();
  renderReadResults(); syncRunButtons(); refreshStale();
  try {
    const data = await api('/api/analyze', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, persona: apiPersona(), setting: state.settings.read, seconds_since_prev: seconds }),
    });
    state.read.result = data;
  } catch (err) {
    state.read.error = err.message;
    state.read.result = null;
  }
  state.read.loading = false;
  renderReadResults(); syncRunButtons(); refreshStale();
}

/* ============================== Arc chart (SVG) ============================== */

function arcLegendHTML() {
  return `<div class="legend">${ARC_SERIES.map((s) => `<span class="legend-item"><i class="legend-swatch" style="background:${s.color}"></i>${esc(s.label)}</span>`).join('')}</div>`;
}

function buildArcChart(arc) {
  const chartId = 'arc-' + (++chartSeq);
  const W = 760, H = 300, L = 44, R = 16, T = 18, B = 32;
  const ts = arc.map((e, i) => Number.isFinite(Number(e.__t)) ? Number(e.__t) : (Number.isFinite(Number(e.t)) ? Number(e.t) : (Number.isFinite(Number(e.start)) ? Number(e.start) : i * 10)));
  const tmin = Math.min(...ts), tmax = Math.max(...ts);
  const evenSpacing = tmax <= tmin;
  const xOf = (i) => arc.length === 1 ? L + (W - L - R) / 2 : evenSpacing ? L + (i / (arc.length - 1)) * (W - L - R) : L + ((ts[i] - tmin) / (tmax - tmin)) * (W - L - R);
  const yOf = (v) => T + ((100 - clamp(v, -100, 100)) / 200) * (H - T - B);
  let svg = '';
  [100, 50, 0, -50, -100].forEach((tick) => {
    const y = yOf(tick);
    svg += `<line class="arc-grid${tick === 0 ? ' zero' : ''}" x1="${L}" x2="${W - R}" y1="${y.toFixed(1)}" y2="${y.toFixed(1)}"/><text class="arc-axis-label" x="${L - 8}" y="${(y + 3.2).toFixed(1)}" text-anchor="end">${tick > 0 ? '+' : ''}${tick}</text>`;
  });
  const tickCount = Math.min(6, arc.length);
  const tickSet = new Set();
  for (let k = 0; k < tickCount; k++) tickSet.add(arc.length === 1 ? 0 : Math.round(k * (arc.length - 1) / Math.max(1, tickCount - 1)));
  Array.from(tickSet).sort((a, b) => a - b).forEach((i) => {
    const x = xOf(i);
    const anchor = arc.length === 1 ? 'middle' : i === 0 ? 'start' : i === arc.length - 1 ? 'end' : 'middle';
    svg += `<text class="arc-axis-label" x="${x.toFixed(1)}" y="${H - 9}" text-anchor="${anchor}">${fmtTime(ts[i])}</text>`;
  });
  ARC_SERIES.forEach((s) => {
    const pts = arc.map((e, i) => ({ x: xOf(i), y: yOf(toNum(e[s.key])) }));
    const d = pts.map((p, i) => `${i ? 'L' : 'M'}${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(' ');
    svg += `<path class="arc-series" d="${d}" stroke="${s.color}"/>`;
    pts.forEach((p, i) => { svg += `<circle class="arc-dot" cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${arc.length > 1 && i === pts.length - 1 ? 3.6 : 2.8}" fill="${s.color}"/>`; });
  });
  svg += `<line class="arc-active" x1="0" x2="0" y1="${T}" y2="${H - B}"/><g class="arc-hover-dots">${ARC_SERIES.map((s) => `<circle data-series="${s.key}" r="4.4" fill="${s.color}" stroke="#fffdf8" stroke-width="1.8"/>`).join('')}</g>`;
  CHART_REGISTRY[chartId] = { arc, ts, xOf, yOf, W, H, L, R, T, B };
  return { chartId, svg: `<svg class="arc-chart" viewBox="0 0 ${W} ${H}" aria-hidden="true" focusable="false">${svg}</svg>` };
}

function tooltipHTML(entry, t) {
  const rows = ARC_SERIES.map((s) => `<div class="tt-row"><span><i class="tt-dot" style="background:${s.color}"></i>${esc(s.label)}</span><b>${signed(entry[s.key])}</b></div>`).join('');
  const tag = entry.tag ? ` · ${esc(entry.tag)}` : '';
  return `<strong>${esc(cap(entry.dominant || 'neutral'))} · ${pct(entry.intensity)}</strong><span class="tt-sub">${fmtTime(t)}${tag}</span>${rows}`;
}

function bindArcCharts(root = document) {
  $$('.arc-chart-wrap', root).forEach((wrap) => {
    if (wrap.dataset.bound === '1') return;
    wrap.dataset.bound = '1';
    const chart = CHART_REGISTRY[wrap.dataset.chartId];
    const svg = wrap.querySelector('svg');
    const tooltip = wrap.querySelector('.chart-tooltip');
    if (!chart || !svg || !tooltip) return;
    const activeLine = svg.querySelector('.arc-active');
    const dots = $$('.arc-hover-dots circle', svg);
    const hide = () => {
      tooltip.hidden = true;
      if (activeLine) activeLine.style.visibility = 'hidden';
      dots.forEach((c) => { c.style.visibility = 'hidden'; });
    };
    const activate = (idx, pointerX) => {
      idx = clamp(idx, 0, chart.arc.length - 1);
      wrap.dataset.activeIndex = String(idx);
      const x = chart.xOf(idx);
      if (activeLine) { activeLine.setAttribute('x1', x.toFixed(1)); activeLine.setAttribute('x2', x.toFixed(1)); activeLine.style.visibility = 'visible'; }
      const entry = chart.arc[idx];
      dots.forEach((c) => {
        const key = c.dataset.series;
        c.setAttribute('cx', x.toFixed(1));
        c.setAttribute('cy', chart.yOf(toNum(entry[key])).toFixed(1));
        c.style.visibility = 'visible';
      });
      tooltip.innerHTML = tooltipHTML(entry, chart.ts[idx]);
      tooltip.hidden = false;
      tooltip.classList.remove('flip');
      const rect = wrap.getBoundingClientRect(), sr = svg.getBoundingClientRect();
      const svgLeft = sr.left - rect.left;
      const px = svgLeft + (x / chart.W) * sr.width;
      const tw = tooltip.offsetWidth || 200;
      let left;
      if (pointerX !== undefined && pointerX !== null) {
        left = pointerX + 14;
        if (left + tw > rect.width - 4) left = pointerX - 14 - tw;
      } else {
        left = px + 12;
        if (left + tw > rect.width - 4) left = px - 12 - tw;
      }
      left = clamp(left, 4, Math.max(4, rect.width - tw - 4));
      tooltip.style.left = left + 'px';
      tooltip.style.transform = 'none';
    };
    const nearest = (clientX) => {
      const sr = svg.getBoundingClientRect();
      const xSvg = ((clientX - sr.left) / Math.max(1, sr.width)) * chart.W;
      let best = 0, bestD = Infinity;
      for (let i = 0; i < chart.arc.length; i++) { const d = Math.abs(chart.xOf(i) - xSvg); if (d < bestD) { bestD = d; best = i; } }
      return best;
    };
    wrap.addEventListener('pointermove', (ev) => { activate(nearest(ev.clientX), ev.clientX - wrap.getBoundingClientRect().left); });
    wrap.addEventListener('pointerdown', (ev) => { activate(nearest(ev.clientX), ev.clientX - wrap.getBoundingClientRect().left); });
    wrap.addEventListener('pointerleave', () => { if (document.activeElement !== wrap) hide(); });
    wrap.addEventListener('focus', () => { const cur = wrap.dataset.activeIndex; activate(cur ? Number(cur) : 0, null); });
    wrap.addEventListener('blur', hide);
    wrap.addEventListener('keydown', (ev) => {
      const cur = Number(wrap.dataset.activeIndex || 0);
      if (ev.key === 'ArrowRight') { ev.preventDefault(); activate(Math.min(chart.arc.length - 1, cur + 1), null); }
      else if (ev.key === 'ArrowLeft') { ev.preventDefault(); activate(Math.max(0, cur - 1), null); }
      else if (ev.key === 'Home') { ev.preventDefault(); activate(0, null); }
      else if (ev.key === 'End') { ev.preventDefault(); activate(chart.arc.length - 1, null); }
      else if (ev.key === 'Escape') { hide(); }
    });
  });
}

/* ============================== Sequence result builder ============================== */

function miniBarRow(label, value, cls) {
  const v = pct(value);
  return `<div class="mini-bar-row"><span>${esc(label)}</span><div class="mini-bar-track"><span class="mini-bar-fill ${cls}" style="width:${v}%"></span></div><span class="mini-bar-val">${v}</span></div>`;
}

function timelineItemHTML(e, i) {
  const dom = e.dominant || 'neutral';
  const top = Array.isArray(e.top) ? e.top : [];
  const tag = e.tag ? ` · ${e.tag}` : '';
  const text = e.text || e.transcript || e.caption || '';
  const stance = e.reflective_stance || e.reflective?.stance || '';
  const mood = (Number.isFinite(Number(e.mood_valence)) || Number.isFinite(Number(e.mood_arousal))) ? `mood V ${signed(e.mood_valence)} · A ${signed(e.mood_arousal)}` : '';
  const t = Number.isFinite(Number(e.__t)) ? Number(e.__t) : toNum(e.t);
  return `<div class="tl-item">
    <div class="tl-marker" aria-hidden="true">${i + 1}</div>
    <div class="tl-card">
      <div class="tl-top"><span class="tl-time">${fmtTime(t)}${esc(tag)}</span><span class="tl-dom"><i class="tl-dot" style="background:${toneColor(dom)}"></i>${esc(cap(dom))} <b>${pct(e.intensity)}</b></span></div>
      ${text ? `<p class="tl-text">${esc(text)}</p>` : ''}
      <div class="mini-bars">${miniBarRow('Fun', e.fun, 'fun')}${miniBarRow('Tension', e.tension, 'tension')}${miniBarRow('Frustration', e.frustration, 'frustration')}</div>
      <div class="tl-foot"><div class="chip-row small">${top.slice(0, 3).map((x) => `<span class="chip">${esc(cap(x.label || ''))} ${pct(x.intensity)}</span>`).join('')}</div><span class="mini-label">${stance ? esc(cap(stance)) + (mood ? ' · ' : '') : ''}${esc(mood)}</span></div>
    </div>
  </div>`;
}

function buildArcResultHTML(data, opts = {}) {
  const rawArc = Array.isArray(data.arc) ? data.arc : [];
  const arc = rawArc.map((e, i) => ({
    ...e, __idx: i,
    __t: Number.isFinite(Number(e.t)) ? Number(e.t) : (Number.isFinite(Number(e.start)) ? Number(e.start) : i * 10),
  }));
  const summary = data.summary || {};
  const peaks = data.peaks || {};
  const persona = data.persona || {};
  const personaName = opts.personaName || persona.name || state.persona?.name || 'Selected person';
  const lensName = opts.lensLabel || (persona.lens ? lensDef(persona.lens).label : lensDef(state.persona?.lens || 'descriptive').label);
  const role = opts.personaRole !== undefined ? opts.personaRole : (persona.role || '');
  const title = data.title || opts.title || 'Emotional arc';
  const eyebrow = opts.eyebrow || (data.mode === 'game' ? 'Game loop reading' : data.mode === 'content' ? 'Content reading' : 'Sequence reading');
  const signals = Array.isArray(summary.signals) ? summary.signals : [];
  const shape = summary.shape || 'Emotional arc';
  const verdict = summary.verdict || '';
  const subParts = [personaName, role, lensName + ' lens'].filter(Boolean);
  const headerHTML = opts.showHeader === false ? '' : `<div class="seq-header">
      <div><p class="eyebrow">${esc(eyebrow)}</p><h2 class="seq-title">${esc(title)}</h2><p class="seq-sub">${esc(subParts.join(' · '))}</p></div>
      <span class="shape-pill">${esc(shape)}</span>
    </div>${verdict ? `<p class="verdict">${esc(verdict)}</p>` : ''}`;

  let chartHTML;
  if (arc.length) {
    const chart = buildArcChart(arc);
    chartHTML = `<div class="panel chart-card">
      <div class="chart-head"><div><h3>${esc(opts.chartTitle || 'Emotional arc')}</h3><span class="mini-label">5 signals · y-axis −100…+100</span></div>${arcLegendHTML()}</div>
      <div class="arc-chart-wrap" data-chart-id="${chart.chartId}" tabindex="0" role="img" aria-label="Line chart of valence, arousal, fun, tension and frustration across the sequence">${chart.svg}<div class="chart-tooltip" hidden></div></div>
      <p class="chart-caption">Valence spans −100 to +100. Fun, tension, frustration, arousal and satisfaction use 0–100. Hover, tap, or focus and use arrow keys to inspect a beat.</p>
    </div>`;
  } else {
    chartHTML = `<div class="panel"><p class="felt-empty">No arc points were returned.</p></div>`;
  }

  const ending = summary.ending_mood || {};
  const moodLabel = ending.label || 'steady';
  const tiles = [
    { lab: 'Avg fun', val: summary.avg_fun, sub: Number.isFinite(Number(summary.peak_fun)) ? `Peak ${Math.round(Number(summary.peak_fun))}` : '', cls: 'accent-fun' },
    { lab: 'Avg tension', val: summary.avg_tension, sub: '', cls: 'accent-tension' },
    { lab: 'Peak frustration', val: summary.peak_frustration, sub: Number.isFinite(Number(summary.peak_frustration_index)) ? `At beat ${Number(summary.peak_frustration_index) + 1}` : '', cls: 'accent-frustration' },
    { lab: 'Avg satisfaction', val: summary.avg_satisfaction, sub: '', cls: 'accent-sat' },
    { lab: 'Avg valence', val: summary.avg_valence, sub: '−100 to +100', fmt: 'signed', cls: '' },
    { lab: 'Avg arousal', val: summary.avg_arousal, sub: '0 to 100', cls: '' },
  ];
  const tilesHTML = tiles.map((t) => { const hasVal = t.val !== null && t.val !== undefined && Number.isFinite(Number(t.val)); return `<div class="metric-tile ${t.cls}"><span class="metric-lab">${esc(t.lab)}</span><span class="metric-val">${hasVal ? (t.fmt === 'signed' ? signed(t.val) : Math.round(Number(t.val))) : '—'}</span>${t.sub ? `<span class="metric-sub">${esc(t.sub)}</span>` : ''}</div>`; }).join('') +
    `<div class="metric-tile mood-tile"><span class="metric-lab">Ending mood</span><span class="metric-val">${esc(cap(moodLabel))}</span><span class="metric-sub">V ${signed(ending.valence)} · A ${signed(ending.arousal)}</span></div>`;

  const signalHTML = signals.length
    ? signals.map((s) => `<div class="signal ${esc(s.type || 'info')}"><span class="signal-mark" aria-hidden="true"></span><div><strong>${esc(s.title || 'Signal')}</strong><p>${esc(s.detail || '')}</p></div></div>`).join('')
    : `<div class="signal info"><span class="signal-mark" aria-hidden="true"></span><div><strong>No strong signals fired</strong><p>No streak, gap, or ending rule crossed its threshold. Read the shape and the event cards for the detail.</p></div></div>`;
  const signalsPanel = `<div class="panel"><div class="panel-head"><h3>Signals</h3><span class="mini-label">Rule-based diagnostics</span></div><div class="signals">${signalHTML}</div></div>`;

  const peakDefs = [
    ['happiest', 'Happiest beat'], ['hardest', 'Hardest beat'], ['most_intense', 'Most intense beat'],
  ];
  const peakCards = peakDefs.map(([key, lab]) => {
    const p = peaks[key]; if (!p) return '';
    const val = Number.isFinite(Number(p.value)) ? Math.round(Number(p.value)) : '—';
    return `<div class="peak-card"><span class="peak-lab">${lab}</span><span class="peak-val">${esc(cap(p.dominant || 'neutral'))} <small>${val} / 100</small></span><span class="peak-sub">Beat ${Number(p.index) + 1} · ${fmtTime(p.t)}</span></div>`;
  }).join('');
  const peaksPanel = peakCards ? `<div class="panel"><div class="panel-head"><h3>Peak moments</h3><span class="mini-label">Where the arc turns</span></div><div class="peak-grid">${peakCards}</div></div>` : '';

  const timelineHTML = (opts.showTimeline !== false && arc.length)
    ? `<div class="subsection-title"><h3>${esc(opts.timelineTitle || 'Event timeline')}</h3><span class="mini-label">${arc.length} beat${arc.length === 1 ? '' : 's'}</span></div><div class="timeline">${arc.map((e, i) => timelineItemHTML(e, i)).join('')}</div>`
    : '';

  return `<div class="seq-block">${headerHTML}${chartHTML}<div class="metric-grid">${tilesHTML}</div>${signalsPanel}${peaksPanel}${timelineHTML}</div>`;
}

/* ============================== Game loop ============================== */

function cloneEvent(ev) {
  return { text: String(ev?.text || ''), tag: String(ev?.tag || ''), seconds: Math.max(0, Math.round(toNum(ev?.seconds, 8))) };
}

function setupGameFromMeta() {
  state.gamePresets = Array.isArray(state.meta?.examples?.game) ? state.meta.examples.game : [];
  if (state.gamePresets.length) {
    loadGamePreset(0, { silent: true });
  } else {
    state.game.selectedPreset = -1;
    state.game.title = '';
    state.game.events = [{ text: '', tag: '', seconds: 0 }, { text: '', tag: '', seconds: 8 }];
    state.game.error = null; state.game.result = null;
  }
  renderGamePresets();
  renderGameBuilder();
  renderGameResults();
}

function loadGamePreset(index, opts = {}) {
  const pre = (state.gamePresets || [])[index];
  if (!pre) return;
  state.game.selectedPreset = index;
  state.game.title = pre.title || '';
  state.game.events = (Array.isArray(pre.events) ? pre.events : []).map(cloneEvent);
  if (!state.game.events.length) state.game.events = [{ text: '', tag: '', seconds: 0 }];
  state.game.error = null; state.game.result = null; state.lastRun.game = null;
  if (!opts.silent) {
    renderGamePresets(); renderGameBuilder(); renderGameResults(); refreshStale(); syncRunButtons();
  }
}

function renderGamePresets() {
  const wrap = $('#game-presets'); if (!wrap) return;
  const presets = state.gamePresets || [];
  if (!presets.length) { wrap.innerHTML = '<span class="mini-label">No presets — write your own loop below</span>'; return; }
  wrap.innerHTML = presets.map((p, i) => `<button type="button" class="loop-preset${i === state.game.selectedPreset ? ' is-active' : ''}" data-action="game-preset" data-index="${i}"><strong>${esc(p.title || 'Untitled loop')}</strong><span>${esc(p.blurb || '')}</span></button>`).join('');
}

function renderGameEvents() {
  const wrap = $('#game-events'); if (!wrap) return;
  const events = state.game.events || [];
  const n = events.length;
  wrap.innerHTML = events.map((ev, i) => {
    const first = i === 0;
    const sec = first ? 0 : Math.max(0, Math.round(toNum(ev.seconds, 8)));
    return `<div class="event-row" data-row="${i}">
      <div class="event-index" aria-hidden="true">${String(i + 1).padStart(2, '0')}</div>
      <div class="event-fields">
        <label class="sr-only" for="event-text-${i}">Event ${i + 1} text</label>
        <textarea class="event-text" id="event-text-${i}" rows="2" maxlength="600" data-event-field="text" data-index="${i}" placeholder="What happens in this beat?">${esc(ev.text || '')}</textarea>
        <div class="event-sub">
          <label class="mini-field">tag<input type="text" data-event-field="tag" data-index="${i}" value="${esc(ev.tag || '')}" placeholder="win, loot…" maxlength="24" autocomplete="off"></label>
          <label class="mini-field">seconds<input type="number" data-event-field="seconds" data-index="${i}" value="${sec}" min="0" max="3600" step="1" ${first ? 'disabled title="The first beat sits at t=0"' : ''} inputmode="numeric"></label>
          <div class="event-tools">
            <button type="button" class="event-tool" data-action="game-up" data-index="${i}" aria-label="Move event ${i + 1} up" title="Move up" ${first ? 'disabled' : ''}>↑</button>
            <button type="button" class="event-tool" data-action="game-down" data-index="${i}" aria-label="Move event ${i + 1} down" title="Move down" ${i === n - 1 ? 'disabled' : ''}>↓</button>
            <button type="button" class="event-tool" data-action="game-remove" data-index="${i}" aria-label="Remove event ${i + 1}" title="Remove event" ${n <= 1 ? 'disabled' : ''}>×</button>
          </div>
        </div>
      </div>
    </div>`;
  }).join('');
  autoGrowAll();
}

function autoGrow(ta) {
  if (!ta) return;
  ta.style.height = 'auto';
  ta.style.height = Math.min(160, Math.max(41, ta.scrollHeight)) + 'px';
}
function autoGrowAll() { $$('#game-events .event-text').forEach(autoGrow); }

function renderGameBuilder() {
  if (!state.metaLoaded) return;
  const title = $('#game-title'); if (title) title.value = state.game.title || '';
  renderGameEvents();
  const sel = $('#game-setting'); if (sel) sel.value = state.settings.game;
}

function moveGameEvent(index, dir) {
  const evs = state.game.events; const j = index + dir;
  if (j < 0 || j >= evs.length) return;
  [evs[index], evs[j]] = [evs[j], evs[index]];
  if (evs[0]) evs[0].seconds = 0;
  renderGameEvents(); refreshStale();
  const target = $(`#game-events [data-row="${j}"] .event-text`); if (target) target.focus();
}

function addGameEvent() {
  if (!state.metaLoaded) return;
  if (state.game.events.length >= 30) return;
  if (state.game.events.length === 1 && !String(state.game.events[0].text || '').trim()) {
    state.game.events.push({ text: '', tag: '', seconds: 8 });
  } else {
    state.game.events.push({ text: '', tag: '', seconds: 8 });
  }
  renderGameEvents(); refreshStale(); syncRunButtons();
  const rows = $$('#game-events .event-text'); const last = rows[rows.length - 1]; if (last) { last.focus(); $('.event-editor')?.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
}

function removeGameEvent(index) {
  const evs = state.game.events; if (evs.length <= 1) return;
  evs.splice(index, 1);
  if (evs[0]) evs[0].seconds = 0;
  renderGameEvents(); refreshStale(); syncRunButtons();
}

function renderGameResults() {
  const box = $('#game-results'); if (!box) return;
  if (state.game.loading) { box.innerHTML = skeletonHTML('Simulating mood carryover across the loop…'); return; }
  if (state.game.error) { box.innerHTML = errorCard('The loop could not be simulated.', state.game.error, 'run-game', 'Run loop again'); return; }
  if (!state.game.result) {
    box.innerHTML = state.metaLoaded
      ? emptyState('Give the loop some beats.', 'Add the moments a player meets in one loop, choose who is playing, and run it. Halo reads each beat, carries mood forward, and charts fun, tension, and frustration.', ['Mood carryover', 'Multi-line arc', 'Peak moments', 'No moral score'])
      : emptyState('Waiting for Halo.', 'Connect the API to load loop presets and the persona bar.', []);
    return;
  }
  box.innerHTML = buildArcResultHTML(state.game.result, { showHeader: true, showTimeline: true, timelineTitle: 'Event timeline', chartTitle: 'Emotional arc' });
  bindArcCharts(box);
}

async function runGame() {
  if (!state.metaLoaded) return;
  const evs = state.game.events.map((ev, i) => ({
    text: String(ev.text || '').trim(), tag: String(ev.tag || '').trim(),
    seconds: i === 0 ? 0 : clamp(Math.round(toNum(ev.seconds)), 0, 3600),
  })).filter((ev) => ev.text);
  if (!evs.length) {
    state.game.error = 'Add at least one event before running the loop. Give the first beat a line of text and press Run again.';
    state.game.result = null; state.game.loading = false;
    renderGameResults(); syncRunButtons(); refreshStale(); return;
  }
  if (evs.length > 30) {
    state.game.error = 'A loop can have at most 30 events. Remove a few and run it again.';
    state.game.result = null; state.game.loading = false;
    renderGameResults(); syncRunButtons(); refreshStale(); return;
  }
  state.game.error = null; state.game.loading = true;
  state.lastRun.game = gameSignature();
  renderGameResults(); syncRunButtons(); refreshStale();
  try {
    const data = await api('/api/sequence', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: (state.game.title || '').trim() || 'Untitled loop', mode: 'game', setting: state.settings.game, persona: apiPersona(), events: evs }),
    });
    state.game.result = data;
  } catch (err) {
    state.game.error = err.message; state.game.result = null;
  }
  state.game.loading = false;
  renderGameResults(); syncRunButtons(); refreshStale();
}

/* ============================== Media ============================== */

const MEDIA_EXTS = new Set(['mp4', 'webm', 'mov', 'mkv', 'mp3', 'wav', 'm4a', 'ogg', 'flac', 'mpeg', 'mpga', 'oga']);
const MAX_MEDIA_BYTES = 80 * 1024 * 1024;
const formatBytes = (b) => { const mb = toNum(b) / (1024 * 1024); return mb >= 1 ? n1(mb, 1) + ' MB' : Math.max(1, Math.round(toNum(b) / 1024)) + ' KB'; };

function validateMediaFile(file) {
  if (!file) return 'Choose a video or audio file first.';
  const ext = String(file.name || '').split('.').pop().toLowerCase();
  const type = String(file.type || '');
  if (!MEDIA_EXTS.has(ext) && !type.startsWith('video/') && !type.startsWith('audio/')) return 'That file type is not supported. Use mp4, webm, mov, mkv, mp3, wav, m4a, ogg, or flac.';
  if (file.size === 0) return 'That file is empty.';
  if (file.size > MAX_MEDIA_BYTES) return `That file is ${formatBytes(file.size)}. The upload limit is 80 MB.`;
  return null;
}

function infoIcon() {
  return `<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="10" cy="10" r="8" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M10 9v5M10 6.2v.2" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>`;
}

function setupMediaFromMeta() {
  const exs = Array.isArray(state.meta?.examples?.media) ? state.meta.examples.media : [];
  state.mediaScriptExamples = exs;
  if (exs.length && !state.media.script) state.media.script = exs[0].transcript || '';
  state.media.mode = 'upload'; state.media.file = null; state.media.error = null; state.media.result = null; state.media.fileError = null; state.media.lastAction = 'upload';
  const ta = $('#media-script'); if (ta) ta.value = state.media.script || '';
  updateScriptCount();
  renderMediaMode(); renderMediaUI(); renderMediaResults();
}

function renderMediaMode() {
  $$('.seg-btn').forEach((b) => { const on = b.dataset.mode === state.media.mode; b.classList.toggle('is-active', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); });
  const up = $('#media-upload-pane'), sc = $('#media-script-pane');
  if (up) up.hidden = state.media.mode !== 'upload';
  if (sc) sc.hidden = state.media.mode !== 'script';
}

function renderMediaUI() {
  renderMediaMode();
  const dz = $('#media-dropzone'), chip = $('#media-file-chip'), err = $('#media-file-error');
  const file = state.media.file;
  if (dz) {
    dz.classList.toggle('has-file', !!file);
    const strong = dz.querySelector('strong'), span = dz.querySelector('span');
    if (strong) strong.textContent = file ? 'Drop a different file' : 'Drop a video or audio file';
    if (span) span.textContent = file ? `${file.name} · click or drop to replace` : 'or click to browse · mp4, webm, mov, mp3, wav, m4a, ogg';
  }
  if (chip) {
    if (file) {
      const ext = String(file.name || '').split('.').pop().toUpperCase().slice(0, 4) || 'FILE';
      chip.hidden = false;
      chip.innerHTML = `<div class="file-ico" aria-hidden="true">${esc(ext)}</div><div class="file-chip-text"><strong>${esc(file.name)}</strong><span>${esc(formatBytes(file.size))}${file.type ? ' · ' + esc(String(file.type).split('/').pop().slice(0, 22)) : ''}</span></div><button type="button" class="text-btn" data-action="media-clear">Remove</button>`;
    } else { chip.hidden = true; chip.innerHTML = ''; }
  }
  if (err) { err.hidden = !state.media.fileError; err.textContent = state.media.fileError || ''; }
  updateScriptCount();
  const sel = $('#media-setting'); if (sel) sel.value = state.settings.media;
}

function setMediaFile(file) {
  if (file) {
    const problem = validateMediaFile(file);
    if (problem) { state.media.fileError = problem; state.media.file = null; }
    else { state.media.fileError = null; state.media.file = file; state.media.error = null; }
  } else {
    state.media.file = null; state.media.fileError = null;
  }
  renderMediaUI(); syncRunButtons(); refreshStale();
}

function stopMediaTimer() { if (mediaTimer) { clearInterval(mediaTimer); mediaTimer = null; } }
function startMediaTimer(label) {
  stopMediaTimer();
  const started = Date.now();
  const tick = () => { const el = $('#media-progress-label'); if (el) el.textContent = `${label} · ${Math.floor((Date.now() - started) / 1000)}s`; };
  tick(); mediaTimer = setInterval(tick, 500);
}

async function runMediaUpload() {
  if (!state.metaLoaded) return;
  const problem = validateMediaFile(state.media.file);
  if (problem) { state.media.fileError = problem; state.media.error = null; renderMediaUI(); return; }
  state.media.error = null; state.media.loading = true; state.media.lastAction = 'upload';
  state.lastRun.media = mediaSignature('upload');
  renderMediaResults(); syncRunButtons(); refreshStale(); startMediaTimer('Transcribing the speech track');
  const fd = new FormData();
  fd.append('file', state.media.file);
  fd.append('persona', JSON.stringify(apiPersona()));
  fd.append('setting', state.settings.media);
  try {
    const data = await api('/api/media', { method: 'POST', body: fd });
    state.media.result = { kind: 'upload', upload: data, snapshot: { personaName: state.persona.name, personaRole: currentPreset()?.role || '', lensLabel: lensDef(state.persona.lens).label, settingLabel: settingLabel(state.settings.media) } };
  } catch (err) {
    state.media.error = err.message; state.media.result = null;
  }
  stopMediaTimer(); state.media.loading = false;
  renderMediaResults(); syncRunButtons(); refreshStale();
}

function splitInto(arr, k) {
  const out = []; const n = arr.length; k = Math.min(k, n);
  for (let i = 0; i < k; i++) { const a = Math.floor(i * n / k), b = Math.floor((i + 1) * n / k); if (b > a) out.push(arr.slice(a, b)); }
  return out;
}

function chunkScript(text) {
  const clean = String(text || '').replace(/\s+/g, ' ').trim();
  if (!clean) return [];
  let sents = clean.split(/(?<=[.!?…])\s+|\s*[\n\r]+\s*/).map((s) => s.trim()).filter(Boolean);
  if (sents.length === 1) sents = clean.split(/(?<=[.!?…])(?=\S)/).map((s) => s.trim()).filter(Boolean);
  if (sents.length < 2) {
    const words = clean.split(/\s+/).filter(Boolean);
    if (words.length < 6) return [clean];
    const k = Math.min(6, Math.max(2, Math.ceil(words.length / 42)));
    return splitInto(words, k).map((w) => w.join(' '));
  }
  if (sents.length <= 8) return sents;
  const k = Math.min(8, Math.max(4, Math.round(sents.length / 2)));
  return splitInto(sents, k).map((part) => part.join(' ')).filter(Boolean);
}

function deriveTitle(text) {
  const words = String(text || '').replace(/\s+/g, ' ').trim().split(/\s+/).filter(Boolean);
  if (!words.length) return 'Untitled script';
  return words.slice(0, 8).join(' ') + (words.length > 8 ? '…' : '');
}

async function runScript() {
  if (!state.metaLoaded) return;
  state.media.lastAction = 'script';
  const ta = $('#media-script'); if (ta) state.media.script = ta.value;
  const text = String(state.media.script || '').trim();
  if (!text) { state.media.error = 'Paste a script or transcript first.'; state.media.result = null; state.media.loading = false; renderMediaResults(); return; }
  const chunks = chunkScript(text);
  if (chunks.length < 2) { state.media.error = 'Add a little more text — Halo needs at least two moments to trace an arc.'; state.media.result = null; state.media.loading = false; renderMediaResults(); return; }
  const events = chunks.map((t, i) => ({ text: t, tag: `part ${i + 1}`, seconds: i === 0 ? 0 : 8 }));
  state.media.error = null; state.media.loading = true; state.media.lastAction = 'script';
  state.lastRun.media = mediaSignature('script');
  renderMediaResults(); syncRunButtons(); refreshStale();
  try {
    const data = await api('/api/sequence', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title: deriveTitle(text), mode: 'content', setting: state.settings.media, persona: apiPersona(), events }),
    });
    state.media.result = { kind: 'script', data, snapshot: { personaName: state.persona.name, personaRole: currentPreset()?.role || '', lensLabel: lensDef(state.persona.lens).label, settingLabel: settingLabel(state.settings.media) } };
  } catch (err) {
    state.media.error = err.message; state.media.result = null;
  }
  state.media.loading = false;
  renderMediaResults(); syncRunButtons(); refreshStale();
}

function renderMediaResults() {
  const box = $('#media-results'); if (!box) return;
  if (state.media.loading) {
    const label = state.media.lastAction === 'script' ? 'Splitting the script and reading each window…' : 'Transcribing the speech track…';
    box.innerHTML = skeletonHTML(label, 'media-progress-label');
    return;
  }
  if (state.media.error) {
    const isScript = state.media.lastAction === 'script';
    box.innerHTML = errorCard(isScript ? 'The script could not be analyzed.' : 'The media could not be analyzed.', state.media.error, isScript ? 'run-script' : 'run-media', isScript ? 'Try the script again' : 'Try the upload again');
    return;
  }
  const res = state.media.result;
  if (!res) {
    box.innerHTML = emptyState('Bring a clip or a script.', 'Upload a video or audio file, or paste a script into the left panel. Halo reads the speech track and builds an emotional arc for your chosen audience profile.', ['Upload: speech track only', 'Script: sentence windows', 'No face or scene analysis']);
    return;
  }
  const snap = res.snapshot || {};
  if (res.kind === 'upload') {
    const u = res.upload || {}; const an = u.analysis || {}; const segs = Array.isArray(u.segments) ? u.segments : [];
    const scope = (u.media && u.media.scope) || 'Speech track only (words and timing). No face, motion, music-semantic, or scene understanding.';
    const arcBlock = buildArcResultHTML({
      arc: an.arc, summary: an.summary, peaks: an.peaks, title: u.filename || 'Uploaded media', mode: 'content',
      persona: { name: snap.personaName, role: snap.personaRole, lens: state.persona?.lens || 'descriptive' },
    }, { personaName: snap.personaName, personaRole: snap.personaRole, lensLabel: snap.lensLabel, eyebrow: 'Media reading', showHeader: true, showTimeline: false, chartTitle: 'Emotional arc' });
    const transcriptPanel = `<div class="panel">
      <div class="panel-head"><h3>Transcript</h3><span class="mini-label">${segs.length} segment${segs.length === 1 ? '' : 's'} · ${esc(fmtDuration(u.duration_sec))}</span></div>
      <div class="seg-list">${segs.length ? segs.map((sg) => `<div class="seg-item"><span class="seg-time">${fmtTime(sg.start)} – ${fmtTime(sg.end)}</span><p class="seg-text">${esc(sg.text || '')}</p></div>`).join('') : '<p class="felt-empty">No timestamped segments were returned.</p>'}</div>
      <p class="panel-foot">${esc(u.notes || 'Halo transcribes the speech track and treats each time window as an emotional event.')}</p>
    </div>`;
    box.innerHTML = `<div class="scope-note">${infoIcon()}<div><strong>Speech-track analysis</strong><p>${esc(scope)}</p></div></div>${arcBlock}${transcriptPanel}`;
    bindArcCharts(box);
  } else {
    const d = res.data || {}; const n = Array.isArray(d.arc) ? d.arc.length : 0;
    const label = `Speech/script content only. The text was split into ${n} sentence window${n === 1 ? '' : 's'}, 8 seconds apart. No voice, face, music, or picture is analyzed.`;
    box.innerHTML = `<div class="scope-note">${infoIcon()}<div><strong>Script content only</strong><p>${esc(label)}</p></div></div>` + buildArcResultHTML(d, {
      personaName: snap.personaName, personaRole: snap.personaRole, lensLabel: snap.lensLabel, eyebrow: 'Content reading',
      showHeader: true, showTimeline: true, timelineTitle: 'Sentence windows', chartTitle: 'Emotional arc',
    });
    bindArcCharts(box);
  }
}

/* ============================== Science ============================== */

async function loadScience(force = false) {
  if (state.scienceLoading) return;
  if (state.scienceLoaded && !force && state.report && state.evidence) { renderScience(); return; }
  const firstLoad = !state.report && !state.evidence;
  state.scienceLoading = true;
  state.scienceError = null;
  state.scienceWarnings = [];
  state.reportError = null;
  state.evidenceError = null;
  if (firstLoad) renderScience();
  const [rep, ev] = await Promise.allSettled([api('/api/report'), api('/api/evidence')]);
  if (rep.status === 'fulfilled') { state.report = rep.value; }
  else { state.reportError = rep.reason?.message || 'Report unavailable'; state.scienceWarnings.push('Model report: ' + state.reportError); }
  if (ev.status === 'fulfilled') { state.evidence = ev.value; }
  else { state.evidenceError = ev.reason?.message || 'Evidence unavailable'; state.scienceWarnings.push('Evidence: ' + state.evidenceError); }
  if (rep.status === 'rejected' && ev.status === 'rejected') state.scienceError = 'The Science data could not be loaded. ' + (state.reportError || '');
  state.scienceLoaded = (rep.status === 'fulfilled' || ev.status === 'fulfilled');
  state.scienceLoading = false;
  renderScience();
}

function renderScience() {
  const box = $('#science-content'); if (!box) return;
  if (state.scienceLoading && !state.report && !state.evidence) { box.innerHTML = skeletonHTML('Loading held-out scores, calibration, and sources…'); return; }
  if (state.scienceError && !state.report && !state.evidence) { box.innerHTML = errorCard('Science data is not available.', state.scienceError, 'retry-science', 'Try again'); return; }
  box.innerHTML = buildScienceHTML();
  $$('.sci-panel', box).forEach((p) => { p.style.animation = 'rise .4s var(--ease) both'; });
}

const fmtR = (v, d = 3) => (Number.isFinite(Number(v)) && v !== null && v !== undefined ? Number(v).toFixed(d) : '—');
const pctWidth = (v) => clamp(toNum(v) * 100, 0, 100).toFixed(1) + '%';
const niceDim = (id) => cap(String(id || '').replace(/_/g, ' '));

function buildScienceHTML() {
  const rep = state.report || {};
  const ev = state.evidence || {};
  const em = rep.emotion || {};
  const intensity = rep.intensity || {};
  const valence = rep.valence || {};
  const appraisal = rep.appraisal || {};
  const ef = em.test?.ensemble_final || {};
  const summary = em.test?.summary || {};
  const cfg = em.config || {};
  const dataset = em.dataset || {};
  const intTargets = intensity.targets || {};
  const intVals = Object.values(intTargets).map((t) => Number(t?.test_pearson_r)).filter(Number.isFinite);
  const intMean = Number.isFinite(Number(intensity.head?.test_mean_pearson_r)) ? Number(intensity.head.test_mean_pearson_r) : (intVals.length ? intVals.reduce((a, b) => a + b, 0) / intVals.length : null);
  const valR = Number.isFinite(Number(valence.test_pearson_r)) ? Number(valence.test_pearson_r) : null;
  const appR = Number.isFinite(Number(appraisal.test_mean_pearson_r)) ? Number(appraisal.test_mean_pearson_r) : null;
  const auxList = [intMean, valR, appR].filter((x) => x !== null && Number.isFinite(x));
  const auxMean = auxList.length ? auxList.reduce((a, b) => a + b, 0) / auxList.length : null;
  const ci = Array.isArray(ef.macro_f1_ci95) && ef.macro_f1_ci95.length === 2 ? ef.macro_f1_ci95 : null;
  const parts = [];

  if (state.scienceWarnings.length) {
    parts.push(`<div class="scope-note">${infoIcon()}<div><strong>Partial data</strong><p>${esc(state.scienceWarnings.join(' · '))}</p></div></div>`);
  }

  if (state.report) {
    parts.push(`<div class="stat-cards">
      <div class="stat-card primary"><span class="stat-index">01 · Primary</span><span class="stat-val">${fmtR(ef.macro_f1, 3)}</span><span class="stat-lab">Held-out macro-F1 · Halo ensemble</span><span class="stat-note">${ci ? `95% bootstrap CI [${fmtR(ci[0], 3)}, ${fmtR(ci[1], 3)}]. ` : ''}28-label GoEmotions test split (${esc(dataset.test ?? '—')} comments). Thresholds, blend and calibration were fixed on dev; the test split was evaluated once.</span></div>
      <div class="stat-card"><span class="stat-index">02 · Calibration</span><span class="stat-val">${fmtR(ef.ece, 3)}</span><span class="stat-lab">Expected calibration error (ECE)</span><span class="stat-note">15 equal-width bins across all label decisions. Lower is better. After per-label Platt scaling fit on dev; raw test ECE was ${fmtR(em.test?.ensemble?.ece_at_05, 3)}.</span></div>
      <div class="stat-card"><span class="stat-index">03 · Auxiliary heads</span><span class="stat-val">${fmtR(auxMean, 3)}</span><span class="stat-lab">Mean held-out Pearson r</span><span class="stat-note">Average of three heads${auxList.length === 3 ? '' : ' (available)'} on frozen test splits: intensity ${fmtR(intMean, 3)}, valence ${fmtR(valR, 3)}, appraisal ${fmtR(appR, 3)}. Not emotion accuracy.</span></div>
    </div>`);
  } else {
    parts.push(`<div class="sci-panel"><div class="sci-panel-head"><div><p class="eyebrow">Model report</p><h2>Report unavailable</h2></div></div><p class="calib-note"><span class="error-msg">${esc(state.reportError || 'The model report could not be loaded.')}</span></p><div class="error-actions"><button type="button" class="btn btn-soft btn-small" data-action="retry-science">Try again</button></div></div>`);
  }

  if (state.report) {
    // RoBERTa is an open pretrained component; the report labels it separately from Halo's trained heads.
    const names = [
      ['nano', 'Halo-Nano', 'From-scratch hashed n-gram neural net'],
      ['mini', 'MiniLM head', 'Frozen MiniLM embeddings + MLP'],
      ['roberta', 'RoBERTa (open)', 'Pretrained SamLowe RoBERTa · MIT, not trained here'],
      ['ensemble', 'Halo ensemble', 'Dev-tuned blend + Platt calibration'],
    ];
    const rows = names.map(([key, name, sub]) => {
      const s = summary[key] || {};
      let at05 = s.macro_f1_at_05;
      let tuned = s.macro_f1_tuned;
      if (key === 'ensemble' && !Number.isFinite(Number(tuned))) tuned = ef.macro_f1;
      return `<div class="cmp-row${key === 'ensemble' ? ' is-ensemble' : ''}">
        <div class="cmp-name"><strong>${esc(name)}</strong><span>${esc(sub)}</span></div>
        <div class="cmp-bars">
          <div class="cmp-line"><span class="cmp-tag">at 0.5</span><div class="cmp-track"><span class="cmp-fill at05" style="width:${pctWidth(at05)}"></span></div><span class="cmp-num">${fmtR(at05, 3)}</span></div>
          <div class="cmp-line"><span class="cmp-tag">Tuned</span><div class="cmp-track"><span class="cmp-fill tuned" style="width:${pctWidth(tuned)}"></span></div><span class="cmp-num">${fmtR(tuned, 3)}</span></div>
        </div>
      </div>`;
    }).join('');
    const chips = [];
    if (dataset.name) chips.push(`<span class="protocol-chip"><b>Data</b> ${esc(dataset.name)}</span>`);
    if (dataset.train !== undefined) chips.push(`<span class="protocol-chip"><b>Split</b> ${esc(dataset.train)} / ${esc(dataset.dev ?? '—')} / ${esc(dataset.test ?? '—')} train / dev / test</span>`);
    if (Number.isFinite(Number(cfg.ensemble_weight_nano))) {
      const rob = Number.isFinite(Number(cfg.ensemble_weight_roberta)) ? ` · RoBERTa ${Math.round(toNum(cfg.ensemble_weight_roberta) * 100)}%` : '';
      chips.push(`<span class="protocol-chip"><b>Blend</b> Nano ${Math.round(toNum(cfg.ensemble_weight_nano) * 100)}% · MiniLM ${Math.round(toNum(cfg.ensemble_weight_mini) * 100)}%${rob}</span>`);
    }
    if (Number.isFinite(Number(cfg.temperature_nano))) {
      const tr = Number.isFinite(Number(cfg.temperature_roberta)) ? ` / ${n1(cfg.temperature_roberta, 2)}` : '';
      chips.push(`<span class="protocol-chip"><b>Temp</b> ${n1(cfg.temperature_nano, 2)} / ${n1(cfg.temperature_mini, 2)}${tr}</span>`);
    }
    chips.push('<span class="protocol-chip"><b>Test policy</b> evaluated once after dev-only choices</span>');
    const dm = [
      ['Micro-F1', ef.micro_f1], ['Weighted-F1', ef.weighted_f1], ['Samples-F1', ef.samples_f1], ['Macro AP', ef.macro_ap],
      ['Brier', ef.brier], ['Labels / gold', ef.avg_labels_gold], ['Labels / pred', ef.avg_labels_predicted], ['Subset acc.', ef.subset_accuracy],
    ].filter(([, v]) => Number.isFinite(Number(v))).map(([k, v]) => `<div class="detail-metric"><span>${esc(k)}</span><b>${fmtR(v, 3)}</b></div>`).join('');
    const eceRaw = em.test?.ensemble?.ece_at_05;
    const eceBeforePlatt = em.test?.ensemble?.ece_before_platt;
    parts.push(`<div class="sci-panel">
      <div class="sci-panel-head"><div><p class="eyebrow">Core classifier · GoEmotions</p><h2>Held-out emotion accuracy</h2></div><p>Macro-F1 weighs all 28 labels equally, so rare emotions count as much as common ones. Tuned thresholds are per-label and chosen on dev.</p></div>
      <div class="protocol-line">${chips.join('')}</div>
      <div class="cmp-legend"><span class="legend-item"><i class="legend-swatch" style="background:#bdb5a5"></i>At 0.5</span><span class="legend-item"><i class="legend-swatch" style="background:var(--vermilion)"></i>Tuned on dev</span><span class="legend-item"><i class="legend-swatch" style="background:var(--teal)"></i>Ensemble at 0.5</span></div>
      <div class="cmp-list">${rows}</div>
      ${dm ? `<div class="detail-metrics">${dm}</div>` : ''}
      <div class="sci-divider" style="margin-top:16px"></div>
      <div class="calib-note" style="margin-top:13px">
        <p><strong>Calibration in plain words.</strong> When Halo says 70%, is it right about 70% of the time? Expected calibration error (ECE) measures the average gap between predicted probability and observed frequency. Raw test ECE was <strong>${fmtR(eceRaw, 3)}</strong>${Number.isFinite(Number(eceBeforePlatt)) && Math.abs(toNum(eceBeforePlatt) - toNum(eceRaw)) > 1e-6 ? `; before Platt scaling it was <strong>${fmtR(eceBeforePlatt, 3)}</strong>` : ''}; after final per-label Platt calibration it was <strong>${fmtR(ef.ece, 3)}</strong>.</p>
        <p>Thresholds call a label present. They do not change the probabilities. Every calibration parameter, blend weight, and threshold was fitted on the dev split. The test split was used for this report only.</p>
      </div>
    </div>`);

    const per = Array.isArray(ef.per_label) ? [...ef.per_label].sort((a, b) => toNum(b.f1) - toNum(a.f1)) : [];
    parts.push(`<div class="sci-panel">
      <div class="sci-panel-head"><div><p class="eyebrow">Per-label breakdown</p><h2>Where the errors live</h2></div><p>Top F1 first. Support is the number of positive examples in the 5,427-comment test split. Rare labels swing widely.</p></div>
      ${per.length ? `<div class="table-wrap"><table class="data-table">
        <thead><tr><th>Emotion</th><th>F1</th><th class="num">Precision</th><th class="num">Recall</th><th class="num">Support</th><th class="num">Threshold</th></tr></thead>
        <tbody>${per.map((p) => `<tr><td class="em-name">${esc(p.emotion || p.label || '—')}</td><td><div class="f1-cell"><div class="f1-track"><span class="f1-fill" style="width:${pctWidth(p.f1)}"></span></div><b>${fmtR(p.f1, 2)}</b></div></td><td class="num">${fmtR(p.precision, 2)}</td><td class="num">${fmtR(p.recall, 2)}</td><td class="num">${p.support !== undefined ? Math.round(toNum(p.support)) : '—'}</td><td class="num">${fmtR(p.threshold, 2)}</td></tr>`).join('')}</tbody>
      </table></div>` : '<p class="felt-empty">Per-label results were not included in the report.</p>'}
    </div>`);

    const auxCards = [];
    if (Object.keys(intTargets).length || intMean !== null) {
      const ext = intensity.external_goemotions_check || {};
      auxCards.push(`<div class="aux-card"><span class="mini-label">SemEval-2018 EI-reg</span><h3>Intensity</h3><div class="aux-big">${fmtR(intMean, 3)}<small>mean Pearson r</small></div>
        <div class="aux-list">${Object.entries(intTargets).map(([name, t]) => `<div class="aux-row"><span>${esc(cap(name))}</span><div class="aux-track"><span class="aux-fill berry" style="width:${pctWidth(t.test_pearson_r)}"></span></div><b>${fmtR(t.test_pearson_r, 2)}</b></div>`).join('')}</div>
        <p class="aux-note">Author-rated tweet intensity for anger, fear, joy and sadness.${Number.isFinite(Number(ext.mean_presence_pearson_r)) ? ` External check: GoEmotions presence scores alone correlate r = ${fmtR(ext.mean_presence_pearson_r, 2)} with those intensity labels.` : ''}</p></div>`);
    }
    if (valR !== null) {
      auxCards.push(`<div class="aux-card"><span class="mini-label">SemEval-2018 V-reg</span><h3>Valence</h3><div class="aux-big">${fmtR(valR, 3)}<small>test Pearson r</small></div>
        <div class="aux-list">
          <div class="aux-row"><span>Test r</span><div class="aux-track"><span class="aux-fill teal" style="width:${pctWidth(valR)}"></span></div><b>${fmtR(valR, 2)}</b></div>
          <div class="aux-row"><span>Test MAE</span><div class="aux-track"><span class="aux-fill teal" style="width:${pctWidth(1 - toNum(valence.test_mae))}"></span></div><b>${fmtR(valence.test_mae, 3)}</b></div>
        </div>
        <p class="aux-note">Held-out split n = ${esc(valence.n_test ?? '—')}. Trained on continuous valence ratings of English tweets.</p></div>`);
    }
    if (appR !== null) {
      const pd = appraisal.per_dimension || {};
      const dims = Object.entries(pd).sort((a, b) => toNum(b[1].test_pearson_r) - toNum(a[1].test_pearson_r));
      auxCards.push(`<div class="aux-card"><span class="mini-label">crowd-enVENT · CC BY 4.0</span><h3>Appraisal</h3><div class="aux-big">${fmtR(appR, 3)}<small>mean Pearson r</small></div>
        <div class="appr-sci-grid">${dims.map(([id, d]) => `<div class="appr-sci-row"><span title="${esc(niceDim(id))}">${esc(niceDim(id))}</span><div class="appr-sci-track"><span class="appr-sci-fill" style="width:${pctWidth(d.test_pearson_r)}"></span></div><b>${fmtR(d.test_pearson_r, 2)}</b></div>`).join('')}</div>
        <p class="aux-note">${dims.length} author-rated appraisal dimensions on held-out event descriptions; mean absolute error ${fmtR(appraisal.test_mean_mae_1to5, 2)} on the 1–5 scale.</p></div>`);
    }
    if (auxCards.length) {
      parts.push(`<div class="sci-panel"><div class="sci-panel-head"><div><p class="eyebrow">Auxiliary heads</p><h2>Intensity, valence, appraisal</h2></div><p>These are separate supervised heads on frozen MiniLM embeddings. Their Pearson r values measure agreement with continuous human ratings and are not comparable to 28-label F1.</p></div><div class="aux-grid">${auxCards.join('')}</div></div>`);
    }
  }

  if (Array.isArray(ev.hypotheses) && ev.hypotheses.length) {
    const cards = ev.hypotheses.map((h, i) => {
      const id = typeof h === 'object' && h ? (h.id || 'P' + (i + 1)) : 'P' + (i + 1);
      const title = typeof h === 'object' && h ? (h.title || '') : '';
      const text = typeof h === 'object' && h ? (h.text || h.body || '') : String(h);
      return `<div class="hyp-card"><span class="hyp-id">${esc(id)}</span>${title ? `<h3>${esc(title)}</h3>` : ''}<p>${esc(text)}</p></div>`;
    }).join('');
    parts.push(`<div class="sci-panel"><div class="sci-panel-head"><div><p class="eyebrow">Pre-training philosophy</p><h2>Design hypotheses</h2></div><p>Written before training. They turn the philosophy review into inspectable product rules; they are hypotheses, not findings about real people.</p></div><div class="hyp-grid">${cards}</div></div>`);
  }

  if (ev.philosophy && (ev.philosophy.emotions || ev.philosophy.morality)) {
    parts.push(`<div class="sci-panel"><div class="sci-panel-head"><div><p class="eyebrow">Two working answers</p><h2>What is an emotion? What is morality?</h2></div><p>The literature does not settle either question. Halo takes a plural, multi-component view and leaves normative verdicts to explicit profiles.</p></div><div class="phil-grid">
      <div class="phil-card"><span class="mini-label">What is an emotion?</span><h3>An appraisal-rich episode</h3><p>${esc(ev.philosophy.emotions || '')}</p></div>
      <div class="phil-card"><span class="mini-label">What is morality?</span><h3>A plural set of concerns</h3><p>${esc(ev.philosophy.morality || '')}</p></div>
    </div></div>`);
  }

  const limits = Array.isArray(ev.limitations) ? ev.limitations : [];
  if (limits.length) {
    parts.push(`<div class="sci-panel"><div class="sci-panel-head"><div><p class="eyebrow">Claim boundaries</p><h2>What Halo does not claim</h2></div><p>Short, factual limits. Read these before using scores in a product or study.</p></div><ul class="limit-list">${limits.map((l) => `<li>${esc(typeof l === 'string' ? l : JSON.stringify(l))}</li>`).join('')}</ul></div>`);
  }

  const sources = Array.isArray(ev.sources) ? ev.sources : [];
  const artifacts = Array.isArray(ev.artifacts) ? ev.artifacts : [];
  if (sources.length || artifacts.length) {
    parts.push(`<div class="science-split">
      ${sources.length ? `<div class="sci-panel"><div class="sci-panel-head"><div><p class="eyebrow">References</p><h2>Sources</h2></div><p>${sources.length} linked sources behind the data, methods and philosophy notes.</p></div><ul class="source-list">${sources.map((s) => { const label = typeof s === 'string' ? s : (s.label || s.title || s.url || 'Source'); const url = typeof s === 'object' && s ? s.url : ''; return `<li>${url ? `<a href="${esc(safeUrl(url))}" target="_blank" rel="noopener noreferrer"><strong>${esc(label)}</strong><span>${esc(hostOf(url) || url)}</span></a>` : `<span class="chip">${esc(label)}</span>`}</li>`; }).join('')}</ul></div>` : ''}
      ${artifacts.length ? `<div class="sci-panel"><div class="sci-panel-head"><div><p class="eyebrow">In the repo</p><h2>Evidence artifacts</h2></div><p>Datasets, reports, research notes and raw predictions live with the code.</p></div><div class="artifact-list">${artifacts.map((a) => { const label = typeof a === 'string' ? a : (a.label || a.path || 'Artifact'); const p = typeof a === 'object' && a ? (a.path || '') : ''; const inner = `<span><strong>${esc(label)}</strong>${p ? `<code>${esc(p)}</code>` : ''}</span><span class="artifact-arrow" aria-hidden="true">↗</span>`; return p ? `<a class="artifact-item" href="${esc(p)}" target="_blank" rel="noopener noreferrer">${inner}</a>` : `<div class="artifact-item">${inner}</div>`; }).join('')}</div></div>` : ''}
    </div>`);
  }

  return `<div class="science-wrap">${parts.join('')}</div>`;
}

/* ============================== Events ============================== */

function handlePersonaRange(input) {
  if (!state.persona) return;
  const group = input.dataset.group, key = input.dataset.key;
  const value = Math.round(toNum(input.value));
  if (group === 'traits') state.persona.traits[key] = value;
  else if (group === 'values') state.persona.values[key] = value;
  else if (group === 'expressiveness') state.persona.expressiveness = value;
  else if (group === 'mood') {
    if (!state.persona.mood) state.persona.mood = { valence: 0, arousal: 0 };
    state.persona.mood[key] = value;
  } else return;
  const row = input.closest('.slider-row');
  const out = row ? row.querySelector('.slider-val') : null;
  if (out) out.textContent = String(value);
  const min = toNum(input.min), max = toNum(input.max, 100);
  input.style.setProperty('--pct', (((value - min) / Math.max(1, max - min)) * 100).toFixed(1) + '%');
  updateTuneSummaries();
  refreshStale();
}

function onInput(ev) {
  const t = ev.target;
  if (!(t instanceof Element)) return;
  if (t.matches('[data-persona-range]')) { handlePersonaRange(t); return; }
  if (t.id === 'read-text') {
    state.read.text = t.value; updateReadCount();
    if (state.read.activeExample >= 0) {
      const ex = state.examples[state.read.activeExample];
      if (!ex || ex.text !== t.value) { state.read.activeExample = -1; renderExamples(); }
    }
    refreshStale(); return;
  }
  if (t.id === 'read-seconds') { state.read.seconds = clamp(toNum(t.value), 0, 86400); refreshStale(); return; }
  if (t.id === 'game-title') { state.game.title = t.value; refreshStale(); return; }
  if (t.closest('#game-events') && t.dataset.eventField) {
    const i = Number(t.dataset.index); const item = state.game.events[i];
    if (!item) return;
    const f = t.dataset.eventField;
    if (f === 'text') { item.text = t.value; autoGrow(t); }
    else if (f === 'seconds') { item.seconds = t.value; }
    else if (f === 'tag') { item.tag = t.value; }
    refreshStale(); return;
  }
  if (t.id === 'media-script') {
    state.media.script = t.value; updateScriptCount(); syncRunButtons(); refreshStale(); return;
  }
}

function onChange(ev) {
  const t = ev.target;
  if (!(t instanceof Element)) return;
  if (t.matches('[data-persona-select]')) {
    const field = t.dataset.personaSelect;
    if (field === 'lens' || field === 'relationship') { state.persona[field] = t.value; updateTuneSummaries(); refreshStale(); }
    return;
  }
  if (t.matches('[data-persona-range]') && t.dataset.group === 'mood') {
    if (state.persona && state.persona.mood) renderPersonaBars();
    return;
  }
  if (t.id === 'read-setting') { state.settings.read = t.value; refreshStale(); return; }
  if (t.id === 'game-setting') { state.settings.game = t.value; refreshStale(); return; }
  if (t.id === 'media-setting') { state.settings.media = t.value; refreshStale(); return; }
  if (t.id === 'media-file') {
    const f = t.files && t.files[0];
    if (f) setMediaFile(f);
    t.value = ''; return;
  }
  if (t.closest('#game-events') && t.dataset.eventField === 'seconds') {
    const i = Number(t.dataset.index);
    const v = clamp(Math.round(toNum(t.value)), 0, 3600);
    if (state.game.events[i]) { state.game.events[i].seconds = i === 0 ? 0 : v; t.value = String(i === 0 ? 0 : v); }
    refreshStale(); return;
  }
}

function onClick(ev) {
  const tabEl = ev.target.closest('[data-tab]');
  if (tabEl) { ev.preventDefault(); setTab(tabEl.dataset.tab); return; }
  const dz = ev.target.closest('#media-dropzone');
  if (dz) { const inp = $('#media-file'); if (inp) inp.click(); return; }
  const actEl = ev.target.closest('[data-action]');
  if (!actEl) return;
  const action = actEl.dataset.action;
  switch (action) {
    case 'preset': selectPreset(actEl.dataset.preset); break;
    case 'reset-person': {
      const pre = presetById(state.persona?.preset);
      if (pre) { const keep = state.tuneOpen; state.persona = clonePreset(pre); state.tuneOpen = keep; renderPersonaBars(); }
      break;
    }
    case 'reset-mood': if (state.persona) { state.persona.mood = null; renderPersonaBars(); } break;
    case 'carry-mood': carryMoodFromRead(); break;
    case 'stimulus-example': selectStimulusExample(Number(actEl.dataset.index), { run: true }); break;
    case 'run-read': if (!state.read.loading) runRead(); break;
    case 'game-preset': loadGamePreset(Number(actEl.dataset.index)); break;
    case 'game-add': addGameEvent(); break;
    case 'game-remove': removeGameEvent(Number(actEl.dataset.index)); break;
    case 'game-up': moveGameEvent(Number(actEl.dataset.index), -1); break;
    case 'game-down': moveGameEvent(Number(actEl.dataset.index), 1); break;
    case 'run-game': if (!state.game.loading) runGame(); break;
    case 'media-mode': {
      const mode = actEl.dataset.mode;
      if (mode === state.media.mode) break;
      state.media.mode = mode; state.media.error = null; state.media.result = null; state.lastRun.media = null;
      renderMediaUI(); renderMediaResults(); syncRunButtons(); refreshStale();
      break;
    }
    case 'run-media': if (!state.media.loading) runMediaUpload(); break;
    case 'run-script': if (!state.media.loading) runScript(); break;
    case 'media-clear': setMediaFile(null); { const inp = $('#media-file'); if (inp) inp.value = ''; } break;
    case 'retry-science': loadScience(true); break;
    case 'retry-meta': if (state.metaLoaded) hideBoot(); else loadMeta(); break;
    default: break;
  }
}

function onKeydown(ev) {
  const t = ev.target;
  if (!(t instanceof Element)) return;
  const tabEl = t.closest('.tab');
  if (tabEl && ['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(ev.key)) {
    const tabs = $$('.tab'); const i = tabs.indexOf(tabEl);
    let next = i;
    if (ev.key === 'ArrowRight') next = (i + 1) % tabs.length;
    else if (ev.key === 'ArrowLeft') next = (i - 1 + tabs.length) % tabs.length;
    else if (ev.key === 'Home') next = 0;
    else if (ev.key === 'End') next = tabs.length - 1;
    setTab(tabs[next].dataset.tab); tabs[next].focus(); ev.preventDefault(); return;
  }
  if (t.id === 'media-dropzone' && (ev.key === 'Enter' || ev.key === ' ')) {
    ev.preventDefault(); const inp = $('#media-file'); if (inp) inp.click(); return;
  }
  if ((ev.metaKey || ev.ctrlKey) && ev.key === 'Enter') {
    if (t.id === 'read-text' && state.metaLoaded && !state.read.loading) { ev.preventDefault(); runRead(); return; }
    if (t.id === 'media-script' && state.metaLoaded && !state.media.loading) { ev.preventDefault(); runScript(); return; }
  }
}

function bindDropzone() {
  const dz = $('#media-dropzone'); if (!dz) return;
  ['dragenter', 'dragover'].forEach((name) => dz.addEventListener(name, (ev) => {
    ev.preventDefault(); ev.stopPropagation();
    if (ev.dataTransfer) ev.dataTransfer.dropEffect = 'copy';
    dz.classList.add('is-drag');
  }));
  ['dragleave', 'dragend'].forEach((name) => dz.addEventListener(name, (ev) => { ev.preventDefault(); dz.classList.remove('is-drag'); }));
  dz.addEventListener('drop', (ev) => {
    ev.preventDefault(); ev.stopPropagation(); dz.classList.remove('is-drag');
    const f = ev.dataTransfer && ev.dataTransfer.files && ev.dataTransfer.files[0];
    if (!f) return;
    state.media.mode = 'upload'; state.media.error = null; state.media.result = null; state.lastRun.media = null;
    renderMediaMode(); renderMediaResults();
    setMediaFile(f);
  });
  window.addEventListener('dragover', (ev) => { if (ev.dataTransfer && Array.from(ev.dataTransfer.types || []).includes('Files')) ev.preventDefault(); });
  window.addEventListener('drop', (ev) => { if (ev.dataTransfer && Array.from(ev.dataTransfer.types || []).includes('Files')) ev.preventDefault(); });
}

function bindGlobalEvents() {
  document.addEventListener('click', onClick);
  document.addEventListener('input', onInput);
  document.addEventListener('change', onChange);
  document.addEventListener('keydown', onKeydown);
  document.addEventListener('toggle', (ev) => {
    if (ev.target && ev.target.matches && ev.target.matches('details.tune')) state.tuneOpen = !!ev.target.open;
  }, true);
  bindDropzone();
}

/* ============================== Boot ============================== */

async function loadMeta() {
  showBoot('loading', 'Waking Halo…');
  try {
    const meta = await api('/api/meta');
    if (!meta || !Array.isArray(meta.persona_presets) || !meta.persona_presets.length) throw new Error('The API returned no persona presets.');
    state.meta = meta;
    state.metaLoaded = true;
    state.examples = Array.isArray(meta.examples?.stimulus) ? meta.examples.stimulus : [];
    const defs = settingDefs();
    const hasSetting = (id) => defs.some((d) => d.id === id);
    state.settings.read = state.examples[0]?.setting && hasSetting(state.examples[0].setting) ? state.examples[0].setting : (hasSetting('casual') ? 'casual' : defs[0].id);
    state.settings.game = hasSetting('competitive') ? 'competitive' : defs[0].id;
    state.settings.media = hasSetting('casual') ? 'casual' : defs[0].id;
    state.persona = clonePreset(meta.persona_presets[0]);
    state.tuneOpen = false;
    state.read.error = null; state.game.error = null; state.media.error = null;
    initStaticControls();
    renderPersonaBars();
    renderExamples();
    setupGameFromMeta();
    setupMediaFromMeta();
    renderReadResults(); renderGameResults(); renderMediaResults();
    hideBoot();
    updateStatusFromMeta();
    syncRunButtons(); refreshStale();
    if (state.examples.length) selectStimulusExample(0, { run: true });
    if (state.activeTab === 'science') loadScience();
  } catch (err) {
    state.metaLoaded = false;
    showBoot('error', 'Halo API is not reachable. ' + err.message);
    setChip(false, 'offline');
    renderReadResults(); renderGameResults(); renderMediaResults(); syncRunButtons();
  }
}

async function init() {
  bindGlobalEvents();
  const initial = (location.hash || '#read').replace(/^#/, '');
  setTab(TABS.includes(initial) ? initial : 'read', { silent: true, noScroll: true });
  pingHealth();
  await loadMeta();
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
else init();

