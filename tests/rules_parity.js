// Runs static/rules.js on the cases tests/test_rules_js.py wrote: node rules_parity.js <in.json> <out.json>
const fs = require('fs');
const Rules = require('../static/rules.js');

const input = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
Rules.init(input.data);
const run = (fn) => { try { return fn(); } catch (e) { return { error: String((e && e.stack) || e) }; } };
fs.writeFileSync(process.argv[3], JSON.stringify({
  extract: input.extract.map(([vt, text, today]) => run(() => {
    const r = Rules.extract(vt, text, today);
    return { ...r, review: Rules.review(vt, r.fields, today) };
  })),
  review: input.review.map(([vt, raw]) => run(() => Rules.review(vt, raw))),
  numbers: input.extract.map(([, text]) => run(() => Rules.numbers(text))),
}));
