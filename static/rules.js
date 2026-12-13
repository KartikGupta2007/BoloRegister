// Offline copy of app/parser.py (extract) and app/risk.py (clean_fields, missing_required, risk_flags), so a
// visit is filled in and checked on the phone with no signal. The word lists and tables come from the server
// (GET /rules.json = schemas.rules_data()); only the logic lives here. tests/test_rules_js.py runs both on the
// same sentences and fails on any difference, so change parser.py or risk.py and this file together.
// Python semantics kept on purpose: Unicode digits and whitespace, banker's rounding, float formatting.
// shortcut: string positions are UTF-16 units, Python's are code points; same for all Indian scripts (BMP).
var Rules = (() => {
  'use strict';
  let D = null;

  // ---------- Python's string and number behaviour ----------
  const WS = '\\t\\n\\v\\f\\r \\x1c-\\x1f\\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000'; // str.isspace
  const WS_RUN = new RegExp(`[${WS}]+`);
  const WS_EDGE = new RegExp(`^[${WS}]+|[${WS}]+$`, 'g');
  const SPLIT = new RegExp(`[${WS},;:!?।|()"'“”‘’]+`);
  const PIECES = /\p{Nd}+(?:\.\p{Nd}+)?|\/|[^\p{Nd}/]+/gu;
  const NUMBER = /^\p{Nd}+(?:\.\p{Nd}+)?$/u;
  const ND = /^\p{Nd}$/u;
  // str.isdigit: decimal digits plus superscript, subscript and circled digits
  const DIGIT = /[\p{Nd}²³¹፩-፱᧚⁰⁴-⁹₀-₉①-⑨⑴-⑼⒈-⒐⓪⓵-⓽⓿❶-❾➀-➈➊-➒]/u;
  const FLOAT = /^[+-]?(?:\d(?:_?\d)*(?:\.(?:\d(?:_?\d)*)?)?|\.\d(?:_?\d)*)(?:[eE][+-]?\d(?:_?\d)*)?$/;

  const pySplit = (s) => s.split(WS_RUN).filter(Boolean);
  const pyStrip = (s) => s.replace(WS_EDGE, '');
  const cpLen = (s) => [...s].length;
  const own = (o, k) => o != null && Object.prototype.hasOwnProperty.call(o, k);
  const get = (o, k) => (own(o, k) && o[k] !== undefined ? o[k] : null);

  // Value of any Unicode decimal digit: they come in runs of ten, 0 to 9
  function digitValue(c) {
    if (c >= '0' && c <= '9') return c;
    const cp = c.codePointAt(0);
    let k = 0;
    while (ND.test(String.fromCodePoint(cp - k - 1))) k += 1;
    return String(k % 10);
  }

  function pyFloat(v) { // float(v)
    if (typeof v === 'boolean') return v ? 1 : 0;
    if (typeof v === 'number') return v;
    if (typeof v !== 'string') throw new TypeError('float() argument');
    const s = pyStrip(v).replace(/\p{Nd}/gu, digitValue);
    if (FLOAT.test(s)) return Number(s.replace(/_/g, ''));
    const m = /^([+-]?)(inf|infinity|nan)$/i.exec(s);
    if (!m) throw new RangeError(`could not convert string to float: '${v}'`);
    return m[2].toLowerCase() === 'nan' ? NaN : m[1] === '-' ? -Infinity : Infinity;
  }

  function floatRepr(x) { // repr(float)
    if (Number.isNaN(x)) return 'nan';
    if (x === Infinity) return 'inf';
    if (x === -Infinity) return '-inf';
    if (x === 0) return Object.is(x, -0) ? '-0.0' : '0.0';
    const a = Math.abs(x);
    if (a >= 1e16 || a < 1e-4) {
      const [m, e] = x.toExponential().split('e');
      return `${m}e${e[0]}${e.slice(1).padStart(2, '0')}`;
    }
    const s = String(x);
    return s.includes('.') ? s : `${s}.0`;
  }

  function pyRepr(v) {
    if (v === null || v === undefined) return 'None';
    if (v === true) return 'True';
    if (v === false) return 'False';
    if (typeof v === 'number') return Number.isInteger(v) && Math.abs(v) < 1e21 ? String(v) : floatRepr(v); // JSON 5 is an int
    if (typeof v === 'string') {
      const body = v.replace(/[\\\n\r\t]/g, (c) => ({ '\\': '\\\\', '\n': '\\n', '\r': '\\r', '\t': '\\t' })[c]);
      return v.includes("'") && !v.includes('"') ? `"${body}"` : `'${body.replace(/'/g, "\\'")}'`;
    }
    if (Array.isArray(v)) return `[${v.map(pyRepr).join(', ')}]`;
    return `{${Object.entries(v).map(([k, x]) => `${pyRepr(k)}: ${pyRepr(x)}`).join(', ')}}`;
  }
  const pyStr = (v) => (typeof v === 'string' ? v : pyRepr(v));
  const intStr = (x) => (Math.abs(x) < 1e21 ? String(Math.trunc(x)) : BigInt(Math.trunc(x)).toString()); // str(int(x))

  function roundHalfEven(x) { // round(x)
    const f = Math.floor(x);
    const diff = x - f;
    return diff > 0.5 ? f + 1 : diff < 0.5 ? f : f % 2 === 0 ? f : f + 1;
  }

  function pyRound(x, nd) { // round(x, nd): half-even on the exact binary value, like Python
    if (!Number.isFinite(x) || Math.abs(x) >= 1e21) return x;
    const [ip, fp] = Math.abs(x).toFixed(100).split('.');
    let digits = (ip + fp.slice(0, nd)).split('').map(Number);
    const rest = fp.slice(nd);
    const up = rest[0] > '5' || (rest[0] === '5' && (/[1-9]/.test(rest.slice(1)) || digits[digits.length - 1] % 2 === 1));
    if (up) {
      let k = digits.length - 1;
      while (k >= 0 && digits[k] === 9) { digits[k] = 0; k -= 1; }
      if (k < 0) digits = [1, ...digits]; else digits[k] += 1;
    }
    const s = digits.join('');
    return Number(`${x < 0 || Object.is(x, -0) ? '-' : ''}${s.slice(0, s.length - nd)}.${s.slice(s.length - nd)}`);
  }

  // ---------- Dates (date.isoformat, comparisons, timedelta) ----------
  const leap = (y) => y % 4 === 0 && (y % 100 !== 0 || y % 400 === 0);
  const DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  function mkDate(y, m, d) {
    if (![y, m, d].every(Number.isInteger) || y < 1 || y > 9999 || m < 1 || m > 12) return null;
    return d >= 1 && d <= (m === 2 && leap(y) ? 29 : DAYS[m - 1]) ? { y, m, d } : null;
  }
  const iso = (t) => `${String(t.y).padStart(4, '0')}-${String(t.m).padStart(2, '0')}-${String(t.d).padStart(2, '0')}`;
  const cmp = (a, b) => a.y - b.y || a.m - b.m || a.d - b.d;
  function addDays(t, n) {
    const dt = new Date(0);
    dt.setUTCFullYear(t.y, t.m - 1, t.d + n);
    return { y: dt.getUTCFullYear(), m: dt.getUTCMonth() + 1, d: dt.getUTCDate() };
  }
  function fromIso(s) { // date.fromisoformat, calendar forms only
    // shortcut: ISO week dates ("2026-W50-1") are not read; Python accepts them, the app never sends them
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(s) || /^(\d{4})(\d{2})(\d{2})$/.exec(s);
    const t = m && mkDate(+m[1], +m[2], +m[3]);
    if (!t) throw new RangeError(`Invalid isoformat string: '${s}'`);
    return t;
  }
  function today(s) {
    if (s) return fromIso(s);
    const n = new Date();
    return { y: n.getFullYear(), m: n.getMonth() + 1, d: n.getDate() };
  }

  // ---------- Setup ----------
  function init(data) {
    const map = (o) => new Map(Object.entries(o));
    const pyRe = (p) => new RegExp(p.replace(/\\(.)/g, (m, c) => (c === 's' ? `[${WS}]` : c === 'S' ? `[^${WS}]` : m)));
    const set = (k) => new Set(data[k]);
    D = {
      vt: data.visit_types, signs: data.danger_signs, wfa: data.wfa, albRank: map(data.albumin_rank),
      digits: map(data.digits), digitRe: new RegExp(`[${Object.keys(data.digits).join('')}]`, 'g'),
      num: map(data.num_words), enUnits: map(data.en_units), enTeens: map(data.en_teens), enTens: map(data.en_tens),
      fraction: map(data.fraction_prefix), tdOrdinal: map(data.td_ordinal), sex: map(data.sex), albWords: map(data.alb_words),
      months: map(data.months), nextWeek: data.next_week,
      kilo: set('kilo'), gram: set('gram'), point: set('point'), correction: set('correction'), disfluency: set('disfluency'),
      bpKeys: set('bp_keys'), bpSep: set('bp_sep'), fillers: set('fillers'), possessive: set('possessive'),
      childWords: set('child_words'), naam: set('naam'), birth: set('birth'), yearUnits: set('year_units'),
      monthUnits: set('month_units'), dayWords: set('day_words'), later: set('later'), laterBefore: set('later_before'),
      daysLater: set('days_later'),
      negAfter: pyRe(data.neg_after), negBefore: pyRe(data.neg_before), negSuffix: data.neg_suffix ? pyRe(data.neg_suffix) : null,
      prepared: new Map(),
    };
    D.fillersPoss = new Set([...D.fillers, ...D.possessive]);
    D.fillersNaam = new Set([...D.fillers, ...D.naam]);
    D.ageUnits = new Set([...D.yearUnits, ...D.monthUnits]);
    D.sau = normalise('सौ');
  }
  function ready() { if (!D) throw new Error('Rules.init(data) first'); }
  function spec(vt) {
    ready();
    if (!own(D.vt, vt)) throw new Error(`unknown visit type: ${vt}`);
    return D.vt[vt].fields;
  }

  // ---------- parser.py ----------
  function normalise(text) {
    return text.toLowerCase().replace(D.digitRe, (c) => D.digits.get(c)).replace(/़/g, '').replace(/ँ/g, 'ं');
  }
  const tok = (t, raw, num = null) => ({ t, raw, num, used: false });

  function split(text) {
    const out = [];
    for (const chunk of text.split(SPLIT)) {
      for (let piece of chunk.match(PIECES) || []) {
        piece = piece.replace(/^[.-]+|[.-]+$/g, '');
        if (piece) out.push(piece);
      }
    }
    return out;
  }

  function tokenize(text) {
    const norm = split(normalise(text));
    let raw = split(text);
    if (norm.length !== raw.length) raw = norm;
    const toks = [];
    norm.forEach((t, i) => {
      if (D.disfluency.has(t) || (toks.length && toks[toks.length - 1].t === t)) return;
      toks.push(tok(t, raw[i], NUMBER.test(t) ? pyFloat(t) : D.num.has(t) ? D.num.get(t) : null));
    });
    return mergeNumbers(mergeEnglish(toks));
  }

  function mergeEnglish(toks) { // "fifty five" -> 55, "one forty" / "one hundred forty" -> 140
    const out = [];
    let unitAt = null;
    let i = 0;
    while (i < toks.length) {
      const t = toks[i].t;
      if (D.enTens.has(t) || D.enTeens.has(t)) {
        let v = D.enTens.get(t) || D.enTeens.get(t);
        let isFloat = false;
        if (D.enTens.has(t) && i + 1 < toks.length && (D.enUnits.get(toks[i + 1].t) || 0) > 0) {
          v += D.enUnits.get(toks[i + 1].t);
          i += 1;
        }
        const last = out[out.length - 1];
        if (unitAt !== null && unitAt === out.length - 1 && (last.num === 1 || last.num === 2)) {
          v += out.pop().num * 100;
          isFloat = true;
        }
        const s = isFloat ? floatRepr(v) : String(v);
        out.push(tok(s, s, v));
        unitAt = null;
      } else if (t === 'hundred' && unitAt !== null && unitAt === out.length - 1) {
        const last = out[out.length - 1];
        out[out.length - 1] = tok(intStr(last.num * 100), '', last.num * 100);
        if (i + 1 < toks.length && toks[i + 1].t === 'and') i += 1;
        const nxt = i + 1 < toks.length ? toks[i + 1].t : '';
        if (D.enTens.has(nxt) || D.enTeens.has(nxt) || D.enUnits.has(nxt)) {
          unitAt = out.length - 1;
          const base = out.pop().num;
          const sub = mergeEnglish(toks.slice(i + 1, i + 3))[0];
          i += D.enTens.has(nxt) && toks.length > i + 2 && D.enUnits.has(toks[i + 2].t) ? 2 : 1;
          out.push(tok(intStr(base + sub.num), '', base + sub.num));
          unitAt = null;
        }
      } else if (D.enUnits.has(t)) {
        out.push(tok(t, toks[i].raw, D.enUnits.get(t)));
        unitAt = out.length - 1;
      } else {
        out.push(toks[i]);
        unitAt = null;
      }
      i += 1;
    }
    return out;
  }

  function mergeNumbers(toks) {
    const out = [];
    let i = 0;
    while (i < toks.length) {
      const tk = toks[i];
      const nxt = i + 1 < toks.length ? toks[i + 1] : null;
      const last = out.length ? out[out.length - 1] : null;
      if (D.fraction.has(tk.t) && nxt && nxt.num !== null) { // "साढ़े दस" -> 10.5
        out.push(tok(nxt.t, nxt.raw, nxt.num + D.fraction.get(tk.t)));
        i += 2;
        continue;
      }
      if (tk.t === D.sau && last && last.num !== null && last.num < 10) { // "एक सौ बीस" -> 120
        let base = out.pop().num * 100;
        if (nxt && nxt.num !== null && nxt.num < 100) { base += nxt.num; i += 1; }
        const s = intStr(base);
        out.push(tok(s, s, base));
        i += 1;
        continue;
      }
      if (D.point.has(tk.t) && last && last.num !== null && nxt && nxt.num !== null && nxt.num < 10
          && Number.isInteger(nxt.num)) { // "दस point पांच" -> 10.5
        const prev = out.pop();
        const val = pyFloat(`${intStr(prev.num)}.${intStr(nxt.num)}`);
        const s = floatRepr(val);
        out.push(tok(s, s, val));
        i += 2;
        continue;
      }
      if (D.correction.has(tk.t) && last && last.num !== null) { // "58 नहीं 56" -> keep the last number
        let j = i;
        while (j < toks.length && D.correction.has(toks[j].t)) j += 1;
        if (j < toks.length && toks[j].num !== null) {
          out.pop();
          i = j;
          continue;
        }
      }
      out.push(tk);
      i += 1;
    }
    return mergeKiloGram(out);
  }

  function mergeKiloGram(toks) { // "9 किलो 400 ग्राम" -> 9.4 किलो
    const out = [];
    let i = 0;
    while (i < toks.length) {
      if (i + 3 < toks.length && toks[i].num !== null && D.kilo.has(toks[i + 1].t) && toks[i + 2].num !== null
          && toks[i + 2].num < 1000 && D.gram.has(toks[i + 3].t)) {
        const val = pyRound(toks[i].num + toks[i + 2].num / 1000, 2);
        const s = floatRepr(val);
        out.push(tok(s, s, val), toks[i + 1]);
        i += 4;
        continue;
      }
      out.push(toks[i]);
      i += 1;
    }
    return out;
  }

  function ageFromDob(day, month, year, now) {
    const dob = mkDate(year, month, day);
    if (!dob) return null;
    const months = (now.y - dob.y) * 12 + now.m - dob.m - (now.d < dob.d ? 1 : 0);
    return months >= 0 && months <= 72 ? months : null;
  }

  function nextWord(toks, i, limit = 2) {
    let j = i + 1;
    while (j < toks.length && D.fillers.has(toks[j].t) && j - i <= limit) j += 1;
    return j < toks.length ? j : null;
  }

  function clauses(transcript) { // split at punctuation, not at decimal points; pad so phrases anchor on word edges
    const cps = [...normalise(transcript)];
    const parts = [];
    let cur = '';
    cps.forEach((c, k) => {
      const cut = ',;:!?।|\n'.includes(c)
        || (c === '.' && !(k > 0 && ND.test(cps[k - 1])) && !(k + 1 < cps.length && ND.test(cps[k + 1])));
      if (cut) { parts.push(cur); cur = ''; } else cur += c;
    });
    parts.push(cur);
    return parts.filter((c) => pyStrip(c)).map((c) => ` ${pySplit(c).join(' ')} `);
  }

  function prepared(vt) {
    if (D.prepared.has(vt)) return D.prepared.get(vt);
    const fields = spec(vt);
    const before = new Map();
    const after = new Map();
    const stop = new Set();
    for (const f of fields) {
      for (const w of f.before || []) {
        const nw = normalise(w);
        stop.add(nw);
        if (['int', 'float', 'date'].includes(f.type)) before.set(nw, f.key);
      }
      for (const w of f.after || []) {
        const nw = normalise(w);
        stop.add(nw);
        after.set(nw, f.key);
      }
      for (const p of f.phrases || []) pySplit(normalise(p)).forEach((w) => stop.add(w));
    }
    const sym = new Set();
    for (const v of Object.values(D.signs)) v.phrases.forEach((p) => sym.add(normalise(p)));
    for (const f of fields) if (f.type === 'bool') f.phrases.forEach((p) => sym.add(normalise(p)));
    const symptoms = [...sym].sort();
    symptoms.forEach((p) => pySplit(p).forEach((w) => stop.add(w)));
    for (const s of [D.bpKeys, D.yearUnits, D.monthUnits]) s.forEach((w) => stop.add(w));
    for (const m of [D.tdOrdinal, D.sex, D.num, D.months]) for (const k of m.keys()) stop.add(k);
    const out = { before, after, stop, symptoms };
    D.prepared.set(vt, out);
    return out;
  }

  function hasPhrase(cls, phrases, symptoms) { // true if a phrase occurs without a nearby negation
    for (const raw of phrases) {
      const p = normalise(raw);
      for (const c of cls) {
        let from = 0;
        while (from <= c.length) {
          const at = c.indexOf(p, from);
          if (at < 0) break;
          const end = at + p.length;
          let tail = c.slice(end, end + 25);
          let cut = tail.length;
          for (const s of symptoms) { const k = tail.indexOf(s); if (k > 0 && k < cut) cut = k; }
          tail = tail.slice(0, cut); // "not" after the NEXT symptom belongs to that symptom
          if (D.negAfter.test(tail) || (D.negSuffix && D.negSuffix.test(tail)) || D.negBefore.test(c.slice(Math.max(0, at - 15), at))) {
            from = end > at ? end : end + 1;
            continue;
          }
          return true;
        }
      }
    }
    return false;
  }

  const nameLike = (tk, stop) => tk.num === null && !DIGIT.test(tk.t) && cpLen(tk.t) > 1 && !stop.has(tk.t)
    && !D.fillers.has(tk.t) && !D.correction.has(tk.t) && tk.t !== '/';

  function title(s) { // str.title on ASCII: "o'brien" -> "O'Brien"
    let out = '';
    let prev = false;
    for (const c of s) {
      const cased = /[A-Za-z]/.test(c);
      out += cased ? (prev ? c.toLowerCase() : c.toUpperCase()) : c;
      prev = cased;
    }
    return out;
  }
  const pretty = (raw) => (/^[\x00-\x7f]*$/.test(raw) ? title(raw) : raw);

  function backtrack(toks, j, stop) { // "Sunita nahi Sunaina" -> [["Sunaina"], end]
    let k = j;
    while (k < toks.length && D.correction.has(toks[k].t)) k += 1;
    if (k === j) return null;
    const words = [];
    while (k < toks.length && words.length < 2 && !toks[k].used && nameLike(toks[k], stop)) {
      words.push(pretty(toks[k].raw));
      k += 1;
    }
    return words.length ? [words, k] : null;
  }

  function resolveDay(day, month, now) {
    if (month) {
      const d = mkDate(now.y, month, day);
      if (!d) return null;
      if (cmp(d, now) >= 0) return iso(d);
      const d2 = mkDate(now.y + 1, month, day);
      return d2 ? iso(d2) : null;
    }
    const d = mkDate(now.y, now.m, day);
    if (!d) return null;
    if (cmp(d, now) > 0) return iso(d);
    const [y, m] = now.m === 12 ? [now.y + 1, 1] : [now.y, now.m + 1];
    const d3 = mkDate(y, m, day);
    return d3 ? iso(d3) : null;
  }

  function extract(vt, transcript, todayIso) {
    const now = today(todayIso);
    const fields = spec(vt);
    const keys = new Set(fields.map((f) => f.key));
    const { before, after, stop, symptoms } = prepared(vt);
    const toks = tokenize(transcript);
    const normText = toks.map((x) => x.t).join(' ');
    const out = new Map();
    const n = toks.length;

    // 1. Blood pressure: "120/80", "120 बटा 80", "बीपी 120 80"
    if (keys.has('bp_systolic')) {
      toks.forEach((tk, i) => {
        if (tk.num === null || tk.used) return;
        let j = i + 2 < n && D.bpSep.has(toks[i + 1].t) ? i + 2 : null;
        if (j === null && i + 1 < n && toks.slice(Math.max(0, i - 3), i).some((x) => D.bpKeys.has(x.t))) j = i + 1;
        if (j !== null && j < n && toks[j].num !== null) {
          const s = tk.num;
          const d = toks[j].num;
          if (s >= 60 && s <= 250 && d >= 30 && d <= 160 && s > d) {
            out.set('bp_systolic', Math.trunc(s));
            out.set('bp_diastolic', Math.trunc(d));
            tk.used = toks[j].used = true;
          }
        }
      });
    }

    // 2. Enums that consume a number: Td dose ("टीटी 2", "टीडी दूसरा", "बूस्टर")
    if (keys.has('td_dose')) {
      const tdKeys = new Set(fields.find((f) => f.key === 'td_dose').before.map(normalise));
      toks.forEach((tk, i) => {
        if (D.tdOrdinal.get(tk.t) === 'Td-Booster') out.set('td_dose', 'Td-Booster');
        if (!tdKeys.has(tk.t)) return;
        if (i > 0 && D.tdOrdinal.has(toks[i - 1].t)) {
          out.set('td_dose', D.tdOrdinal.get(toks[i - 1].t));
          toks[i - 1].used = true;
          return;
        }
        for (const nx of toks.slice(i + 1, i + 4)) {
          if ((nx.num === 1 || nx.num === 2) && !nx.used) {
            out.set('td_dose', nx.num === 1 ? 'Td1' : 'Td2');
            nx.used = true;
            break;
          }
          if (D.tdOrdinal.has(nx.t)) {
            out.set('td_dose', D.tdOrdinal.get(nx.t));
            nx.used = true;
            break;
          }
        }
      });
    }
    if (keys.has('urine_albumin')) {
      const albKeys = new Set(fields.find((f) => f.key === 'urine_albumin').before.map(normalise));
      toks.forEach((tk, i) => {
        if (!albKeys.has(tk.t)) return;
        for (const nx of toks.slice(i + 1, i + 5)) {
          if ([1, 2, 3, 4].includes(nx.num) && !nx.used) {
            out.set('urine_albumin', `${Math.trunc(nx.num)}+`);
            nx.used = true;
            break;
          }
          if (D.albWords.has(nx.t)) {
            out.set('urine_albumin', D.albWords.get(nx.t));
            break;
          }
        }
      });
    }
    if (keys.has('sex')) toks.forEach((tk) => { if (D.sex.has(tk.t)) out.set('sex', D.sex.get(tk.t)); });

    // 3. Child age: "2 साल 3 महीने", "डेढ़ साल", "8 महीने का"
    if (keys.has('age_months')) {
      let months = null;
      toks.forEach((tk, i) => {
        const j = tk.num !== null && !tk.used ? nextWord(toks, i, 0) : null;
        if (j !== null && D.ageUnits.has(toks[j].t)) {
          months = (months || 0) + tk.num * (D.yearUnits.has(toks[j].t) ? 12 : 1);
          tk.used = true;
        }
      });
      if (months !== null) out.set('age_months', roundHalfEven(months));
    }

    // 4. Next visit: "15 तारीख", "15 दिसंबर", "10 दिन बाद", "अगले हफ्ते"
    if (keys.has('next_visit')) {
      toks.forEach((tk, i) => {
        if (tk.num === null || tk.used) return;
        let j = nextWord(toks, i, 0);
        if (j !== null && j + 1 < n && cpLen(toks[j].t) <= 2 && D.months.has(toks[j + 1].t)) j += 1; // "15th December"
        const birth = toks.slice(Math.max(0, i - 2), i).some((x) => D.birth.has(x.t));
        if (j !== null && D.months.has(toks[j].t) && tk.num >= 1 && tk.num <= 31 && birth) {
          tk.used = true; // "जन्म 10 जनवरी 2025" is a date of birth, not the next visit
          const yr = j + 1 < n && toks[j + 1].num && toks[j + 1].num >= 2000 && toks[j + 1].num <= 2100 ? toks[j + 1] : null;
          if (yr !== null) {
            yr.used = true;
            if (keys.has('age_months')) {
              const age = ageFromDob(Math.trunc(tk.num), D.months.get(toks[j].t), Math.trunc(yr.num), now);
              if (age !== null && !out.has('age_months')) out.set('age_months', age);
            }
          }
        } else if (j !== null && D.months.has(toks[j].t) && tk.num >= 1 && tk.num <= 31) {
          out.set('next_visit', resolveDay(Math.trunc(tk.num), D.months.get(toks[j].t), now));
          tk.used = true;
        } else if (j !== null && tk.num >= 1 && tk.num <= 366 && (D.daysLater.has(toks[j].t) || (D.dayWords.has(toks[j].t) && (
          (j + 1 < n && D.later.has(toks[j + 1].t)) || (i > 0 && D.laterBefore.has(toks[i - 1].t)))))) {
          out.set('next_visit', iso(addDays(now, Math.trunc(tk.num))));
          tk.used = true;
        }
      });
      // month first: "December 15", "జనవరి 5న"
      const units = new Set([...after.keys(), ...D.kilo, ...D.yearUnits, ...D.monthUnits, ...D.dayWords]);
      toks.slice(0, -1).forEach((tk, i) => {
        const nx = toks[i + 1];
        const unitAfter = i + 2 < n && units.has(toks[i + 2].t);
        if (D.months.has(tk.t) && nx.num !== null && !nx.used && nx.num >= 1 && nx.num <= 31 && Number.isInteger(nx.num)
            && !unitAfter && !toks.slice(Math.max(0, i - 2), i).some((x) => D.birth.has(x.t))) {
          out.set('next_visit', resolveDay(Math.trunc(nx.num), D.months.get(tk.t), now));
          nx.used = true;
        }
      });
      if (D.nextWeek.some((p) => normText.includes(p)) && !out.has('next_visit')) out.set('next_visit', iso(addDays(now, 7)));
    }

    // 5. Every remaining number -> one field, by unit after or keyword before
    const unplaced = [];
    toks.forEach((tk, i) => {
      if (tk.num === null || tk.used) return;
      let field = null;
      for (let k = i - 1; k > Math.max(-1, i - 5); k--) { // keyword before, stop at another number
        if (toks[k].num !== null) break;
        if (before.has(toks[k].t)) {
          const f = before.get(toks[k].t);
          let p = k - 1;
          while (p >= 0 && D.fillersPoss.has(toks[p].t)) p -= 1;
          // "17 বছর বয়স, 8 মাস": that age word closes the previous number, it doesn't open this one
          if (p >= 0 && (after.get(toks[p].t) === f || (toks[p].num !== null && after.get(toks[k].t) === f))) break;
          field = f;
          break;
        }
      }
      if (field === null) {
        const j = nextWord(toks, i);
        if (j !== null && after.has(toks[j].t)) field = after.get(toks[j].t);
      }
      if (field === null) { // last resort: a keyword just after the number ("30 iron ki goli")
        for (let k = i + 1; k < Math.min(n, i + 4); k++) {
          if (toks[k].num !== null) break;
          if (before.has(toks[k].t) || after.has(toks[k].t)) {
            field = before.get(toks[k].t) || after.get(toks[k].t);
            break;
          }
        }
        if (field === 'next_visit') field = null; // a count is not a visit day
      }
      if (field === null) {
        unplaced.push(tk.num);
        return;
      }
      tk.used = true;
      if (field === 'next_visit') {
        if (tk.num >= 1 && tk.num <= 31) out.set('next_visit', resolveDay(Math.trunc(tk.num), null, now));
      } else out.set(field, tk.num); // later mention wins: "वजन 58 ... वजन 56"
    });

    // 6. Text fields: after their keyword ("पति रमेश", "नाम सुनीता"), else leading words for name
    if (keys.has('mother_name')) { // "सुनीता की बेटी", "Sunita ka beta" -> mother
      for (let k = 1; k < n - 1; k++) {
        if (D.possessive.has(toks[k].t) && D.childWords.has(toks[k + 1].t) && nameLike(toks[k - 1], stop)) {
          const start = k >= 2 && nameLike(toks[k - 2], stop) && !toks[k - 2].used ? k - 2 : k - 1;
          out.set('mother_name', toks.slice(start, k).map((x) => pretty(x.raw)).join(' '));
          toks.slice(start, k + 2).forEach((x) => { x.used = true; });
          break;
        }
      }
    }
    // "name" goes last so "पति का नाम रमेश" is claimed by husband_name, not by the generic "नाम" cue
    const textFields = fields.filter((f) => f.type === 'text');
    for (const f of [...textFields.filter((x) => x.key !== 'name'), ...textFields.filter((x) => x.key === 'name')]) {
      const cues = new Set((f.before || []).map(normalise));
      for (let i = 0; i < n; i++) {
        const tk = toks[i];
        if (!cues.has(tk.t) || tk.used) continue;
        let j = i + 1;
        let possessive = false;
        let naam = false;
        while (j < n && D.fillersNaam.has(toks[j].t)) {
          possessive = possessive || D.possessive.has(toks[j].t);
          naam = naam || D.naam.has(toks[j].t);
          j += 1;
        }
        if (possessive && !naam) continue; // "माँ का दूध" is not a name; "माँ का नाम पूजा" is
        let words = [];
        while (j < n && words.length < 2 && !toks[j].used && nameLike(toks[j], stop)) {
          words.push(pretty(toks[j].raw));
          j += 1;
        }
        if (words.length) {
          const fixed = backtrack(toks, j, stop);
          if (fixed) [words, j] = fixed;
          out.set(f.key, words.join(' '));
          toks.slice(i, j).forEach((x) => { x.used = true; });
          break;
        }
      }
    }
    if (!out.has('name')) {
      let words = [];
      let lead = 0;
      while (lead < n && D.fillers.has(toks[lead].t)) lead += 1; // "आज अर्जुन को..."
      const cls = clauses(transcript);
      const limit = cls.length > 1 ? Math.max(1, pySplit(cls[0]).length - lead) : 2; // the name ends at the comma
      let end = lead;
      for (const tk of toks.slice(lead, lead + Math.min(2, limit))) {
        if (tk.used || !nameLike(tk, stop)) break;
        words.push(pretty(tk.raw));
        end += 1;
      }
      const fixed = words.length ? backtrack(toks, end, stop) : null;
      if (fixed) words = fixed[0];
      if (words.length) out.set('name', words.join(' '));
    }

    // 7. Phrase-based fields
    const cls = clauses(transcript);
    if (keys.has('danger_signs')) {
      const signs = Object.keys(D.signs).filter((k) => hasPhrase(cls, D.signs[k].phrases, symptoms));
      if (signs.length) out.set('danger_signs', signs);
    }
    for (const f of fields) if (f.type === 'bool' && hasPhrase(cls, f.phrases, symptoms)) out.set(f.key, true);

    const res = {};
    for (const [k, v] of out) if (v !== null) res[k] = v;
    return { fields: res, unplaced };
  }

  function numbers(transcript) {
    ready();
    return tokenize(transcript).filter((x) => x.num !== null).map((x) => x.num);
  }

  // ---------- risk.py ----------
  const YES = ['true', '1', 'yes', 'haan', 'हाँ'];
  function cleanFields(vt, raw) {
    const clean = {};
    const problems = [];
    for (const f of spec(vt)) {
      const key = f.key;
      const orig = get(raw, key);
      let val = orig;
      if (val === null || val === '' || (Array.isArray(val) && val.length === 0)) continue;
      try {
        if (f.type === 'int') {
          const x = pyFloat(val);
          if (!Number.isFinite(x)) throw new RangeError('cannot convert float to integer');
          val = roundHalfEven(x);
        } else if (f.type === 'float') val = pyRound(pyFloat(val), 1);
        else if (f.type === 'text') val = [...pyStrip(pyStr(val))].slice(0, 80).join('');
        else if (f.type === 'bool') val = typeof val === 'boolean' ? val : YES.includes(pyStr(val).toLowerCase());
        else if (f.type === 'enum') { if (!f.options.includes(val)) throw new RangeError('not an option'); }
        else if (f.type === 'multi') val = Array.isArray(val) ? val.filter((v) => f.options.includes(v)) : [];
        else if (f.type === 'date') val = iso(fromIso(pyStr(val)));
      } catch {
        problems.push(`${key}: could not read '${pyStr(orig)}'`);
        continue;
      }
      if ((f.type === 'int' || f.type === 'float') && !(f.min <= val && val <= f.max)) {
        problems.push(pyStrip(`${key}: ${f.type === 'int' ? intStr(val) : floatRepr(val)} is outside ${f.min}–${f.max} ${f.unit ?? ''}`));
        continue;
      }
      clean[key] = val;
    }
    return [clean, problems];
  }

  const missingRequired = (vt, fields) => spec(vt).filter((f) => f.required && !own(fields, f.key)).map((f) => f.key);
  const flag = (level, code, hi, en) => ({ level, code, hi, en });

  function riskFlags(vt, f) {
    const flags = [];
    if (vt === 'anc') {
      const sys = get(f, 'bp_systolic');
      const dia = get(f, 'bp_diastolic');
      const albumin = get(f, 'urine_albumin');
      const alb = albumin !== null && D.albRank.has(albumin) ? D.albRank.get(albumin) : -1;
      const htn = (sys !== null && sys >= 140) || (dia !== null && dia >= 90);
      if (dia !== null && dia >= 110 && alb >= D.albRank.get('3+')) {
        flags.push(flag('high', 'severe_pre_eclampsia', 'गंभीर प्री-एक्लेम्पसिया — तुरंत FRU भेजें',
          'Severe pre-eclampsia (diastolic ≥110 + albumin 3+): urgent FRU referral'));
      } else if (htn && alb >= D.albRank.get('2+')) {
        flags.push(flag('high', 'pre_eclampsia', 'प्री-एक्लेम्पसिया (बीपी ≥140/90 + एल्ब्यूमिन 2+) — तुरंत PHC रेफ़र करें',
          'Pre-eclampsia (BP ≥140/90 + albumin ≥2+): refer to PHC-MO now'));
      } else if (htn) {
        flags.push(flag('high', 'high_bp', 'बीपी ज़्यादा (≥140/90) — दोबारा नापें, PHC रेफ़र करें',
          'High BP (≥140/90): re-measure, refer to PHC-MO'));
      }
      const hb = get(f, 'hb_g_dl');
      if (hb !== null && hb < 5) {
        flags.push(flag('high', 'very_severe_anaemia', 'बहुत गंभीर खून की कमी (Hb <5) — तुरंत भर्ती',
          'Very severe anaemia (Hb <5): hospitalise immediately'));
      } else if (hb !== null && hb < 7) {
        flags.push(flag('high', 'severe_anaemia', 'गंभीर खून की कमी (Hb <7) — हाई-रिस्क, FRU रेफ़र करें',
          'Severe anaemia (Hb <7): high-risk pregnancy, refer to FRU'));
      } else if (hb !== null && hb < 10) {
        flags.push(flag('medium', 'moderate_anaemia', 'मध्यम खून की कमी (Hb 7–9.9) — रोज़ 2 IFA, हर महीने Hb जाँच',
          'Moderate anaemia (Hb 7–9.9): 2 IFA daily, re-test Hb monthly'));
      } else if (hb !== null && hb < 11) {
        flags.push(flag('medium', 'mild_anaemia', 'हल्की खून की कमी (Hb 10–10.9) — रोज़ 2 IFA',
          'Mild anaemia (Hb 10–10.9): 2 IFA daily'));
      }
      const signs = get(f, 'danger_signs');
      if (signs !== null && (Array.isArray(signs) ? signs.length : signs)) {
        flags.push(flag('high', 'danger_signs', 'खतरे के लक्षण — तुरंत अस्पताल भेजें',
          'Danger signs present: send to hospital now'));
      }
      const age = get(f, 'age_years');
      if (age !== null && (age < 18 || age > 35)) {
        flags.push(flag('medium', 'age_risk', 'उम्र <18 या >35 — हाई-रिस्क प्रेग्नेंसी', 'Age <18 or >35: high-risk pregnancy'));
      }
      if ((own(f, 'months_pregnant') ? f.months_pregnant : 0) >= 4 && !own(f, 'td_dose')) {
        flags.push(flag('low', 'td_pending', 'टीडी टीका दर्ज नहीं', 'Td dose not recorded'));
      }
    } else if (vt === 'child') {
      const muac = get(f, 'muac_cm');
      const age = get(f, 'age_months');
      const w = get(f, 'weight_kg');
      const sex = get(f, 'sex');
      if (w !== null && sex !== null && own(D.wfa, sex) && age !== null && age >= 0 && age <= 60) { // WHO tables stop at 60 months
        const [minus3, minus2] = D.wfa[sex][age];
        if (w < minus3) {
          flags.push(flag('high', 'underweight_severe', 'बहुत कम वजन (−3 SD से नीचे) — PHC जाँच, 6 माह से छोटा हो तो NRC',
            'Severely underweight (WAZ < −3): PHC screening in 3–5 days; under 6 months refer to NRC'));
        } else if (w < minus2) {
          flags.push(flag('medium', 'underweight_moderate', 'कम वजन (−2 SD से नीचे) — पूरक पोषण, हर 15 दिन विज़िट',
            'Moderately underweight (WAZ < −2): supplementary nutrition, fortnightly visits'));
        }
      }
      const inMuacAge = age === null || (age >= 6 && age <= 59); // MUAC cut-offs apply to 6–59 months
      if (get(f, 'oedema')) {
        flags.push(flag('high', 'sam_oedema', 'दोनों पैरों में सूजन — गंभीर कुपोषण (SAM), NRC रेफ़र करें',
          'Bilateral oedema: SAM, refer to NRC'));
      }
      if (muac !== null && inMuacAge && muac < 11.5) {
        flags.push(flag('high', 'sam_muac', 'MUAC <11.5 सेमी — गंभीर कुपोषण (SAM), NRC रेफ़र करें', 'MUAC <11.5 cm: SAM, refer to NRC'));
      } else if (muac !== null && inMuacAge && muac < 12.5) {
        flags.push(flag('medium', 'mam_muac', 'MUAC 11.5–12.5 सेमी — मध्यम कुपोषण (MAM)',
          'MUAC 11.5–12.5 cm: MAM, extra nutrition and follow-up'));
      }
    }
    return flags;
  }

  // main._review: never trust the values as typed; flags come from the cleaned values
  function review(vt, raw) {
    const [fields, problems] = cleanFields(vt, raw || {});
    return { fields, problems, missing: missingRequired(vt, fields), flags: riskFlags(vt, fields) };
  }

  return { init, extract, review, numbers };
})();
if (typeof module !== 'undefined') module.exports = Rules;
