'use strict';

const $ = (s) => document.querySelector(s);
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode: run without persistence */ } },
  del(k) { try { localStorage.removeItem(k); } catch { /* ignore */ } },
};

// el('p', {class: 'x'}, 'text', child) — never innerHTML, so spoken names can't inject markup
function el(tag, attrs = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === 'class') n.className = v;
    else if (k === 'style') n.style.cssText = v;
    else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
    else if (k in n && k !== 'list') n[k] = v;
    else n.setAttribute(k, v === true ? '' : v);
  }
  for (const c of kids.flat()) if (c != null && c !== false) n.append(c.nodeType ? c : String(c));
  return n;
}

// ---------- Languages ----------
// [code, native name, English name, Web Speech locale]
const LANGS = [
  ['en', 'English', 'English', 'en-IN'], ['hi', 'हिन्दी', 'Hindi', 'hi-IN'], ['bn', 'বাংলা', 'Bengali', 'bn-IN'],
  ['mr', 'मराठी', 'Marathi', 'mr-IN'], ['gu', 'ગુજરાતી', 'Gujarati', 'gu-IN'], ['pa', 'ਪੰਜਾਬੀ', 'Punjabi', 'pa-IN'],
  ['ta', 'தமிழ்', 'Tamil', 'ta-IN'], ['te', 'తెలుగు', 'Telugu', 'te-IN'], ['kn', 'ಕನ್ನಡ', 'Kannada', 'kn-IN'],
  ['ml', 'മലയാളം', 'Malayalam', 'ml-IN'],
];
const langOf = (code) => LANGS.find((l) => l[0] === code) || LANGS[0];
let EN = {};
let T = {};
const has = (k) => k in T || k in EN;
function t(k, vars) {
  let s = T[k] ?? EN[k] ?? k;
  if (vars && typeof s === 'string') s = s.replace(/\{(\w+)\}/g, (m, n) => (n in vars ? vars[n] : m));
  return s;
}

const S = {
  token: store.get('token', null),
  worker: store.get('worker', null),
  schemas: store.get('schemas', null),
  lang: store.get('lang', 'en'),
  speech: store.get('speech', null),
  vt: 'anc',
  regVt: 'anc',
  review: null,
  view: 'login',
};

async function loadLang(code) {
  const get = async (c) => { const r = await fetch(`/i18n/${c}.json`); if (!r.ok) throw new Error(r.status); return r.json(); };
  if (!EN['rec.fill']) EN = await get('en');
  try { T = code === 'en' ? EN : await get(code); } catch { T = EN; code = 'en'; }
  S.lang = code;
  store.set('lang', code);
  document.documentElement.lang = code;
  applyI18n();
}

function applyI18n() {
  document.querySelectorAll('[data-i18n]').forEach((n) => { n.textContent = t(n.dataset.i18n); });
  document.querySelectorAll('[data-i18n-ph]').forEach((n) => { n.placeholder = t(n.dataset.i18nPh); });
  document.querySelectorAll('[data-i18n-aria]').forEach((n) => n.setAttribute('aria-label', t(n.dataset.i18nAria)));
  $('#lang-name').textContent = langOf(S.lang)[1];
  const tiles = (onPick) => LANGS.map(([code, native, english]) => el('button', {
    type: 'button', class: 'lang-tile', lang: code, 'aria-pressed': String(code === S.lang), onclick: () => onPick(code),
  }, el('span', { class: 'native' }, native), code === 'en' ? null : el('small', { lang: 'en' }, english)));
  $('#login-langs').replaceChildren(...tiles(setLang));
  $('#lang-grid').replaceChildren(...tiles((c) => { $('#lang-dialog').close(); setLang(c); }));
  $('#lang').replaceChildren(...LANGS.map(([, native, english, speech]) => el('option', { value: speech, selected: speech === speechLang() },
    english === native ? native : `${native} (${english})`)));
  updateSync();
}

const speechLang = () => S.speech || langOf(S.lang)[3];

async function setLang(code) {
  S.speech = null; // speech follows the new UI language; the record screen can still change it
  store.del('speech');
  await loadLang(code);
  rerender();
}
$('#lang-btn').addEventListener('click', () => $('#lang-dialog').showModal());

function rerender() {
  if (S.view === 'home') goHome();
  else if (S.view === 'register') openRegister(S.regVt);
  else if (S.view === 'record') {
    $('#rec-title').textContent = t(`vt.${S.vt}`);
    renderSamples();
    if (!M.want) setMic(false);
    if (S.review) renderReview(collect());
  }
}

// ---------- API + offline queue ----------
async function api(path, opts = {}) {
  const headers = { 'Content-Type': 'application/json', ...(S.token ? { Authorization: `Bearer ${S.token}` } : {}) };
  const res = await fetch(path, { ...opts, headers });
  if (res.status === 401 && S.token) { logout(); throw Object.assign(new Error('session expired'), { status: 401 }); }
  if (!res.ok) {
    let msg = res.statusText;
    try { const d = (await res.json()).detail; msg = typeof d === 'string' ? d : 'Invalid data'; } catch { /* keep statusText */ }
    throw Object.assign(new Error(msg), { status: res.status });
  }
  return (res.headers.get('content-type') || '').includes('json') ? res.json() : res;
}
const isNetworkError = (e) => e && e.status === undefined;

const queue = () => store.get('queue', []);
function enqueue(v) { store.set('queue', [...queue(), v]); updateSync(); }

async function flush() {
  for (const v of queue()) {
    try {
      await api('/api/visits', { method: 'POST', body: JSON.stringify(v) });
    } catch (e) {
      if (isNetworkError(e) || e.status >= 500) break;
      if (e.status !== 409) continue; // keep it for a later retry; 409 = already stored
    }
    store.set('queue', queue().filter((q) => q.id !== v.id));
  }
  updateSync();
}

function updateSync() {
  const b = $('#sync');
  const n = queue().length;
  b.hidden = !S.token;
  b.className = 'sync' + (!navigator.onLine ? ' offline' : n ? ' pending' : '');
  const text = !navigator.onLine ? (n ? t('sync.offline_n', { n }) : t('sync.offline')) : n ? t('sync.pending', { n }) : t('sync.ok');
  b.title = text;
  b.replaceChildren(el('span', { class: 'dot', 'aria-hidden': 'true' }), el('span', { class: 'txt' }, text));
}
window.addEventListener('online', () => { flush(); toast(t('sync.back_online')); });
window.addEventListener('offline', updateSync);

// ---------- UI helpers ----------
let toastTimer;
function toast(msg) {
  const box = $('#toast');
  box.textContent = msg;
  box.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { box.hidden = true; }, 3600);
}

function show(view) {
  stopMic({ discard: true });
  S.view = view;
  document.querySelectorAll('.view').forEach((v) => { v.hidden = v.id !== `v-${view}`; });
  updateSync();
  window.scrollTo(0, 0);
}
document.querySelectorAll('[data-go]').forEach((b) => b.addEventListener('click', () => goHome()));

const fieldsOf = (vt) => S.schemas[vt].fields;
const fieldLabel = (vt, f) => (has(`f.${vt}.${f.key}`) ? t(`f.${vt}.${f.key}`) : t(`f.${f.key}`));
const unitLabel = (f) => (f.unit === 'years' || f.unit === 'months' ? t(`u.${f.unit}`) : f.unit);
function optionLabel(f, o) {
  if (f.key === 'sex') return t(`sex.${o}`);
  if (f.key === 'danger_signs') return t(`ds.${o}`);
  if (f.key === 'urine_albumin' && has(`alb.${o}`)) return t(`alb.${o}`);
  return o;
}
function fmt(f, v) {
  if (v == null || v === '') return '';
  if (f.type === 'multi') return v.map((o) => optionLabel(f, o)).join(', ');
  if (f.type === 'bool') return v ? t('rev.yes') : '';
  if (f.type === 'enum') return optionLabel(f, v);
  return f.unit && typeof v === 'number' ? `${v} ${unitLabel(f)}` : String(v);
}
function facts(vt, f) {
  const items = vt === 'anc'
    ? [f.months_pregnant && `${f.months_pregnant} ${t('u.months')}`, f.bp_systolic && `BP ${f.bp_systolic}/${f.bp_diastolic ?? '?'}`,
      f.hb_g_dl && `Hb ${f.hb_g_dl}`, f.weight_kg && `${f.weight_kg} kg`]
    : [f.age_months != null && `${f.age_months} ${t('u.months')}`, f.weight_kg && `${f.weight_kg} kg`, f.muac_cm && `MUAC ${f.muac_cm}`];
  return items.filter(Boolean).map((x) => el('span', {}, x));
}
const flagTitle = (fl) => (has(`flag.${fl.code}`) ? t(`flag.${fl.code}`) : fl.en);
const pills = (flags) => flags.filter((x) => x.level !== 'low').map((x) => el('span', { class: `pill ${x.level}` }, flagTitle(x)));
const locale = () => `${S.lang}-IN`;
const isToday = (iso) => new Date(iso).toDateString() === new Date().toDateString();

// ---------- Login ----------
$('#login-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const err = $('#login-err');
  err.hidden = true;
  try {
    const r = await api('/api/login', { method: 'POST', body: JSON.stringify({ worker_id: $('#wid').value, pin: $('#pin').value }) });
    S.token = r.token; S.worker = r.worker;
    store.set('token', r.token); store.set('worker', r.worker);
    S.vt = S.regVt = r.worker.role === 'aww' ? 'child' : 'anc';
    await start();
  } catch (ex) {
    err.textContent = isNetworkError(ex) ? t('login.err_offline') : t('login.err_wrong');
    err.hidden = false;
  }
});

function logout() {
  S.token = S.worker = null;
  store.del('token'); store.del('worker');
  $('#pin').value = '';
  show('login');
}
$('#logout').addEventListener('click', logout);

async function start() {
  try { S.schemas = await api('/api/schemas'); store.set('schemas', S.schemas); } catch (e) { if (!S.schemas) throw e; }
  await goHome();
  flush();
}

// ---------- Home ----------
const myVt = () => (S.worker.role === 'aww' ? 'child' : 'anc');
$('#rec-main').addEventListener('click', () => openRecord(myVt()));

async function goHome() {
  show('home');
  const w = S.worker;
  $('#hello').textContent = t('home.hello', { name: w.name });
  $('#who-role').textContent = t(`role.${w.role}`);
  $('#who-village').textContent = w.village;
  $('#rec-main-vt').textContent = t(`vt.${myVt()}`);
  const other = Object.keys(S.schemas).find((vt) => vt !== myVt());
  $('#secondary').replaceChildren(
    el('button', { class: 'ghost', type: 'button', onclick: () => openRegister(myVt()) }, icon('i-book'), t('home.view_register')),
    el('button', { class: 'ghost', type: 'button', onclick: () => openRecord(other) }, icon('i-mic'), t('home.record_other', { vt: t(`vt.${other}`) })));

  const pending = queue().map((v) => ({ ...v, flags: [], pending: true }));
  let saved = [];
  try { saved = await api('/api/visits?limit=100'); } catch { /* offline: show pending only */ }
  if (S.view !== 'home') return;
  const today = [...pending, ...saved].filter((v) => isToday(v.recorded_at));
  const stat = (n, label, cls) => el('div', { class: `stat ${cls}` }, el('b', {}, String(n)), el('span', {}, label));
  $('#stats').replaceChildren(
    stat(today.length, t('home.stat_visits'), ''),
    stat(today.filter((v) => v.flags.some((f) => f.level === 'high')).length, t('home.stat_risk'), 'risk'),
    stat(pending.length, t('home.stat_pending'), pending.length ? 'wait' : ''));

  const items = [...pending, ...saved].slice(0, 15);
  $('#recent').replaceChildren(...(items.length ? items.map((v) => {
    const high = v.flags.some((f) => f.level === 'high');
    return el('li', { class: high ? 'high' : '' },
      el('div', { class: 'row-top' }, el('b', {}, v.fields.name || t('home.no_name')),
        el('time', { datetime: v.recorded_at }, new Date(v.recorded_at).toLocaleString(locale(), { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }))),
      el('div', { class: 'facts' }, el('span', { class: 'vt' }, t(`vt.${v.visit_type}`)), facts(v.visit_type, v.fields)),
      (v.pending || v.flags.length) ? el('div', {}, v.pending ? el('span', { class: 'pill pending' }, t('home.pending')) : null, pills(v.flags)) : null);
  }) : [el('li', { class: 'empty' }, t('home.empty'))]));
}

function icon(id, size = 20) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('width', size); svg.setAttribute('height', size); svg.setAttribute('aria-hidden', 'true');
  const use = document.createElementNS('http://www.w3.org/2000/svg', 'use');
  use.setAttribute('href', `#${id}`);
  svg.append(use);
  return svg;
}

// ---------- Record ----------

function setStep(step) {
  const order = ['speak', 'check', 'save'];
  document.querySelectorAll('#steps li').forEach((li) => {
    const d = order.indexOf(li.dataset.step) - order.indexOf(step);
    li.className = d < 0 ? 'done' : d === 0 ? 'on' : '';
    if (d === 0) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current');
  });
}

function renderSamples() {
  $('#samples').replaceChildren(...t(`samples.${S.vt}`).map((s) => el('button', {
    class: 'chip', type: 'button', title: s,
    onclick: () => { stopMic({ discard: true }); M.segs = []; showUndo(); $('#transcript').value = s; fill(); },
  }, s)));
}

function openRecord(vt) {
  S.vt = vt;
  S.review = null;
  show('record');
  setStep('speak');
  $('#rec-title').textContent = t(`vt.${vt}`);
  $('#transcript').value = '';
  M.segs = [];
  showUndo();
  $('#review').hidden = true;
  $('#lang').value = speechLang();
  renderSamples();
  setMic(false);
}

$('#lang').addEventListener('change', (e) => { S.speech = e.target.value; store.set('speech', S.speech); });

// ---------- Mic: hold to talk, or tap once for hands-free ----------
// Speech arrives in parts ("segments"). Pauses, Chrome's restarts and network blips never lose a part,
// and the worker can take the last part back by voice ("scratch that") or with the Undo button.
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const SCRATCH = /(?:^|\s)(scratch that|delete that|undo that|cancel that|मिटा दो|हटा दो|mita do|hata do)[\s.!?।]*$/i;
const FILLER = /(^|\s)(?:um+|uh+|uhm|hmm+|erm?|अं|उम्म|हम्म)(?=\s|$)/gi;
const HOLD_MS = 400; // pressed longer than this = push-to-talk; shorter = tap for hands-free
const IDLE_MS = 30000; // hands-free stops itself after this much silence
const M = { want: false, mode: '', rec: null, base: '', segs: [], from: 0, interim: '', retries: 0, err: null,
  t0: 0, heard: 0, voice: 0, tick: null, downAt: 0, tapToStop: false, fillAfter: true, discard: false };

// "um", and the same word twice in a row (stutter, or Chrome repeating itself after a restart)
const tidy = (text) => text.replace(FILLER, ' ').split(/\s+/).filter((w, i, a) => w && w.toLowerCase() !== (a[i - 1] || '').toLowerCase()).join(' ');

function renderTranscript() {
  $('#transcript').value = [M.base, ...M.segs].filter(Boolean).join(' ');
  showUndo();
}
function showUndo() { $('#undo').hidden = !M.segs.length; }

function addFinal(text) {
  const f = tidy(text);
  if (!f) return;
  const cmd = f.match(SCRATCH);
  if (cmd) { // "…scratch that": drop this part, or the one before if the command came on its own
    if (!f.slice(0, cmd.index).trim() && M.segs.length) M.segs.pop();
    toast(t('rec.undone'));
    renderTranscript();
    return;
  }
  const lc = (x) => x.toLowerCase();
  const last = M.segs.length > M.from ? M.segs[M.segs.length - 1] : null;
  if (last && lc(f).startsWith(lc(last))) M.segs[M.segs.length - 1] = f; // Android re-sends the whole session so far
  else if (!(last && lc(last).endsWith(lc(f)))) M.segs.push(f); // ...or repeats the last part exactly
  renderTranscript();
}

function setMic(on) {
  const mic = $('#mic');
  mic.classList.toggle('listening', on);
  mic.setAttribute('aria-pressed', String(on));
  mic.setAttribute('aria-label', t(on ? 'rec.stop' : 'rec.start'));
  $('#meter').hidden = !on;
  $('#mic-hint').hidden = on || !SR;
  $('#transcript').readOnly = on; // typing while speech is arriving would be overwritten
  if (!on) $('#live').textContent = '';
  status(!SR ? t('rec.no_speech_support') : !on ? t('rec.tap_to_speak') : M.mode === 'hold' ? t('rec.holding') : t('rec.listening'));
}
const status = (msg) => { $('#mic-status').textContent = msg; };

function startMic(mode) {
  if (!SR) { toast(t('rec.no_speech_support')); return; }
  if (M.want) return;
  if (!navigator.onLine) { toast(t('rec.net_needed')); return; } // Chrome's recogniser is online-only
  Object.assign(M, { want: true, mode, base: $('#transcript').value.trim(), segs: [], retries: 0, err: null,
    t0: Date.now(), heard: Date.now(), fillAfter: true, discard: false });
  setMic(true);
  clearInterval(M.tick);
  M.tick = setInterval(onTick, 250);
  listen();
}

function stopMic({ fill: fillAfter = true, discard = false } = {}) {
  if (!M.want && !M.rec) return;
  Object.assign(M, { want: false, fillAfter, discard });
  clearInterval(M.tick);
  if (M.rec) { try { discard ? M.rec.abort() : M.rec.stop(); } catch { finish(); } } else finish(); // onend calls finish
}

function finish() {
  if (!M.discard && M.interim) addFinal(M.interim); // words cut off by a break are kept, not lost
  M.interim = '';
  setMic(false);
  if (!M.discard && M.fillAfter && $('#transcript').value.trim()) fill();
}

// Android Chrome ignores `continuous` and ends after ~1 s of silence; desktop ends after ~15 s.
// So restart until the worker stops; each restart is a new session whose results join the same transcript.
function listen() {
  let rec;
  try { rec = new SR(); } catch { M.want = false; finish(); return; }
  M.rec = rec;
  M.from = M.segs.length;
  rec.lang = speechLang();
  rec.continuous = true;
  rec.interimResults = true;
  rec.onresult = (e) => {
    let interim = '';
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const r = e.results[i];
      if (r.isFinal) addFinal(r[0].transcript); else interim += `${r[0].transcript} `;
    }
    M.interim = interim.trim();
    $('#live').textContent = M.interim;
    M.heard = M.voice = Date.now();
    if (M.retries) { M.retries = 0; setMic(true); }
  };
  rec.onspeechstart = () => { M.voice = Date.now(); };
  rec.onerror = (e) => {
    M.err = e.error;
    const fatal = { 'not-allowed': 'rec.mic_denied', 'service-not-allowed': 'rec.mic_denied', 'audio-capture': 'rec.mic_busy',
      'language-not-supported': 'rec.lang_unsupported' }[e.error];
    if (fatal) { M.want = false; toast(t(fatal)); }
  };
  rec.onend = () => {
    M.rec = null;
    if (M.interim && !M.discard) addFinal(M.interim); // a break mid-sentence keeps the unfinished words
    M.interim = '';
    $('#live').textContent = '';
    if (!M.want) { finish(); return; }
    if (M.err === 'network') { // a blip: keep everything, retry quietly with backoff
      if (M.retries >= 3) { M.want = false; clearInterval(M.tick); toast(t('rec.lost')); finish(); return; }
      M.retries += 1;
      status(t('rec.reconnecting'));
      M.err = null;
      setTimeout(() => { if (M.want && !M.rec) listen(); }, 600 * 2 ** M.retries);
      return;
    }
    M.err = null;
    listen();
  };
  try { rec.start(); } catch { M.rec = null; M.want = false; finish(); }
}

function onTick() {
  const s = Math.floor((Date.now() - M.t0) / 1000);
  $('#mic-time').textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
  $('#meter').classList.toggle('hearing', Date.now() - M.voice < 900);
  if (M.mode === 'free' && Date.now() - M.heard > IDLE_MS) { toast(t('rec.idle_stop')); stopMic(); }
}

const micBtn = $('#mic');
micBtn.addEventListener('contextmenu', (e) => e.preventDefault()); // long-press must not open a menu
micBtn.addEventListener('pointerdown', (e) => {
  if (e.button !== 0) return;
  if (M.want) { M.tapToStop = true; return; }
  try { micBtn.setPointerCapture(e.pointerId); } catch { /* not all browsers */ }
  M.downAt = Date.now();
  startMic('hold');
});
micBtn.addEventListener('pointerup', () => {
  if (M.tapToStop) { M.tapToStop = false; stopMic(); return; }
  if (!M.downAt) return;
  const held = Date.now() - M.downAt;
  M.downAt = 0;
  if (!M.want) return;
  if (held >= HOLD_MS) stopMic(); // push-to-talk: letting go ends it
  else { M.mode = 'free'; setMic(true); } // quick tap: hands-free until the next tap
});
micBtn.addEventListener('pointercancel', () => { if (M.downAt) { M.downAt = 0; if (M.want) stopMic(); } });
micBtn.addEventListener('click', (e) => { // keyboard (Enter/Space) only; pointer clicks are handled above
  if (e.detail !== 0) return;
  if (M.want) stopMic(); else startMic('free');
});

$('#undo').addEventListener('click', () => {
  if (!M.segs.length) return;
  M.segs.pop();
  renderTranscript();
  toast(t('rec.undone'));
});
// Once she edits the text by hand, the spoken parts no longer line up with it, so Undo goes away
$('#transcript').addEventListener('input', () => { M.segs = []; showUndo(); });

$('#fill').addEventListener('click', () => (M.want ? stopMic() : fill()));
async function fill() {
  const transcript = $('#transcript').value.trim();
  if (!transcript) { toast(t('rec.need_text')); return; }
  const btn = $('#fill');
  btn.disabled = true;
  try {
    S.review = await api('/api/extract', { method: 'POST', body: JSON.stringify({ visit_type: S.vt, transcript }) });
  } catch (e) {
    if (!isNetworkError(e) && e.status < 500) { toast(e.message); return; }
    S.review = { fields: {}, flags: [], missing: [], problems: [], unplaced: [], engine: 'manual' };
    toast(t('rec.offline_manual'));
  } finally { btn.disabled = false; }
  renderReview();
  setStep('check');
  $('#review').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
}

function renderFlags(r) {
  const flags = r.flags || [];
  $('#flags').replaceChildren(...(flags.length
    ? flags.map((f) => el('div', { class: `flag ${f.level}` }, el('b', {}, flagTitle(f)),
      has(`flag.${f.code}.do`) ? el('span', {}, t(`flag.${f.code}.do`)) : null))
    : [el('div', { class: 'flag ok' }, el('b', {}, t('rev.no_flags')))]));
  document.querySelectorAll('#form [data-key]').forEach((n) => n.classList.toggle('missing', (r.missing || []).includes(n.dataset.key)));
  const p = $('#problems');
  p.hidden = !(r.problems || []).length;
  p.textContent = (r.problems || []).join('; ');
}

// values: re-render keeps what the worker already typed (used when the language changes mid-review)
function renderReview(values) {
  const r = S.review;
  const fields = values || r.fields;
  $('#review').hidden = false;
  $('#engine').replaceChildren(el('b', {}, t(`rev.engine_${r.engine}`)), ' ', t('rev.check_all'));
  const un = $('#unplaced');
  un.hidden = !r.unplaced?.length;
  un.textContent = t('rev.unplaced', { nums: (r.unplaced || []).join(', ') });
  let n = 0;
  $('#form').replaceChildren(...fieldsOf(S.vt).map((f) => fieldInput(f, fields[f.key], values ? 0 : n++)));
  renderFlags(r);
}

function fieldInput(f, v, order) {
  const filled = v != null && v !== '' && !(Array.isArray(v) && !v.length);
  const caption = el('span', { class: 'cap' }, fieldLabel(S.vt, f), f.unit ? el('small', {}, ` (${unitLabel(f)})`) : null,
    f.required ? el('em', {}, t('rev.required')) : null);
  const wrap = (input, full) => el('div', { class: `field${full ? ' full' : ''}${filled ? ' filled' : ''}`, 'data-key': f.key, style: `--d:${order * 45}ms` },
    el('label', {}, caption, input));
  switch (f.type) {
    case 'text': return wrap(el('input', { name: f.key, value: v ?? '', autocomplete: 'off', oninput: recheck }), true);
    case 'int': case 'float':
      return wrap(el('input', { name: f.key, type: 'number', inputMode: f.type === 'int' ? 'numeric' : 'decimal', step: f.type === 'int' ? '1' : '0.1', min: f.min, max: f.max, value: v ?? '', oninput: recheck }));
    case 'date': return wrap(el('input', { name: f.key, type: 'date', value: v ?? '', oninput: recheck }));
    case 'enum':
      return wrap(el('select', { name: f.key, onchange: recheck }, el('option', { value: '' }, t('rev.not_set')),
        f.options.map((o) => el('option', { value: o, selected: o === v }, optionLabel(f, o)))));
    case 'bool':
      return el('div', { class: `field full${filled ? ' filled' : ''}`, 'data-key': f.key, style: `--d:${order * 45}ms` },
        el('label', { class: 'check' }, el('input', { name: f.key, type: 'checkbox', checked: !!v, onchange: recheck }), caption));
    case 'multi':
      return el('fieldset', { class: `field full${filled ? ' filled' : ''}`, 'data-key': f.key, style: `--d:${order * 45}ms` },
        el('legend', { class: 'cap' }, fieldLabel(S.vt, f)),
        el('div', { class: 'multi' }, f.options.map((o) => el('label', {},
          el('input', { type: 'checkbox', name: f.key, value: o, checked: (v || []).includes(o), onchange: recheck }),
          optionLabel(f, o)))));
    default: return el('div');
  }
}

function collect() {
  const out = {};
  for (const f of fieldsOf(S.vt)) {
    if (f.type === 'multi') {
      const vals = [...document.querySelectorAll(`#form input[name="${f.key}"]:checked`)].map((n) => n.value);
      if (vals.length) out[f.key] = vals;
      continue;
    }
    const n = document.querySelector(`#form [name="${f.key}"]`);
    if (!n) continue;
    if (f.type === 'bool') { if (n.checked) out[f.key] = true; continue; }
    const val = n.value.trim();
    if (val === '') continue;
    out[f.key] = f.type === 'int' || f.type === 'float' ? Number(val) : val;
  }
  return out;
}

let recheckTimer;
function recheck(e) {
  e?.target?.closest('.field')?.classList.toggle('filled', e.target.type === 'checkbox' ? e.target.checked : e.target.value !== '');
  clearTimeout(recheckTimer);
  recheckTimer = setTimeout(async () => {
    try {
      const r = await api('/api/check', { method: 'POST', body: JSON.stringify({ visit_type: S.vt, fields: collect() }) });
      S.review = { ...S.review, flags: r.flags, missing: r.missing, problems: r.problems };
      renderFlags(S.review);
    } catch { /* offline: flags refresh on save */ }
  }, 350);
}

$('#save').addEventListener('click', async () => {
  const fields = collect();
  const missing = fieldsOf(S.vt).filter((f) => f.required && !(f.key in fields));
  if (missing.length) { toast(t('rev.required_missing', { fields: missing.map((f) => fieldLabel(S.vt, f)).join(', ') })); return; }
  setStep('save');
  const visit = {
    id: crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`,
    visit_type: S.vt, transcript: $('#transcript').value.trim(), fields,
    engine: S.review?.engine || 'manual', recorded_at: new Date().toISOString(),
  };
  const btn = $('#save');
  btn.disabled = true;
  try {
    const saved = await api('/api/visits', { method: 'POST', body: JSON.stringify(visit) });
    const high = saved.flags.filter((f) => f.level === 'high').length;
    toast(high ? t('rev.saved_high', { n: high }) : t('rev.saved'));
  } catch (e) {
    if (!isNetworkError(e) && e.status < 500) { toast(e.message); setStep('check'); return; }
    enqueue(visit); // offline or server error: keep it on the phone and retry later
    toast(t('rev.saved_offline'));
  } finally { btn.disabled = false; }
  goHome();
});

// ---------- Register ----------
async function openRegister(vt) {
  S.regVt = vt;
  show('register');
  $('#reg-tabs').replaceChildren(...Object.keys(S.schemas).map((k) => el('button', {
    type: 'button', role: 'tab', 'aria-selected': String(k === vt), onclick: () => openRegister(k),
  }, t(`vt.${k}`))));
  $('#reg-title').textContent = t('reg.title', { vt: t(`vt.${vt}`) });
  $('#print-head').textContent = `${S.worker.name} (${S.worker.id}), ${S.worker.village}, ${new Date().toLocaleDateString(locale())}`;
  let rows = [];
  try { rows = (await api(`/api/visits?visit_type=${vt}&limit=500`)).reverse(); } catch { toast(t('reg.need_net')); }
  if (S.view !== 'register' || S.regVt !== vt) return;
  const fields = fieldsOf(vt);
  $('#reg-empty').hidden = rows.length > 0;
  $('#reg').replaceChildren(
    el('thead', {}, el('tr', {}, el('th', {}, t('reg.no')), el('th', {}, t('reg.date')),
      fields.map((f) => el('th', {}, fieldLabel(vt, f), f.unit ? el('small', {}, unitLabel(f)) : null)), el('th', {}, t('reg.risk')))),
    el('tbody', {}, rows.map((v, i) => {
      const level = v.flags.some((f) => f.level === 'high') ? 'high' : v.flags.some((f) => f.level === 'medium') ? 'medium' : '';
      return el('tr', { class: level ? `risk-${level}` : '' }, el('td', { class: 'num' }, i + 1),
        el('td', {}, new Date(v.recorded_at).toLocaleDateString(locale())),
        fields.map((f) => el('td', {}, fmt(f, v.fields[f.key]))),
        el('td', {}, v.flags.map((f) => el('span', { class: `pill ${f.level}` }, flagTitle(f)))));
    })));
}
$('#print').addEventListener('click', () => window.print());
$('#csv').addEventListener('click', async () => {
  try {
    const res = await api(`/api/visits.csv?visit_type=${S.regVt}`);
    const url = URL.createObjectURL(await res.blob());
    el('a', { href: url, download: `register-${S.regVt}-${S.worker.id}.csv` }).click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch { toast(t('reg.csv_need_net')); }
});

// ---------- Boot ----------
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
loadLang(S.lang).catch(() => {}).finally(() => {
  if (S.token && S.worker) {
    S.vt = S.regVt = myVt();
    start().catch(() => show('login'));
  } else {
    show('login');
  }
});
