"""static/rules.js (the phone's offline parser and risk checks) must give exactly the server's answers."""
import json
import random
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest

from app import parser
from app.main import _review
from app.schemas import VISIT_TYPES, rules_data
from tests.test_languages import CASES as LANG_CASES
from tests.test_parser import CASES as PARSER_CASES
from tests.test_robustness import NUMBERS, VOCAB

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")

TODAYS = [date(2026, 11, 28), date(2026, 12, 31), date(2024, 2, 29), date(2026, 1, 31)]
EXTRA = [
    "", " ", "????", "नहीं नहीं नहीं", "बीपी / / 80", "999999999 दिन बाद", "next visit in 99999999999 days", "बटा", "120 बटा",
    "साढ़े", "point", "एक सौ", "9 किलो ग्राम", "जन्म 31 फरवरी 2025", "‍‌",
    "BP one forty by ninety, weight fifty five kilo", "bp one hundred and twenty five over eighty five",
    "Sunita nahi Sunaina, 7 mahine", "Sunita ki beti Anjali 2 saal ki", "Td booster laga, albumin trace",
    "hb saade nau, wajan paune 50", "दस point पांच", "9 किलो 125 ग्राम", "बच्चा राहुल जन्म 10 जनवरी 2025",
    "next visit 15th december", "agli visit agle hafte", "in 10 days", "December 15", "o'brien mc5x 7 months",
    "Rekha, pati Ramesh, umar 17 saal, sir dard nahi, sujan hai", "koi sujan nahi aur bukhar hai",
    "Sunita 7 mahine 7 mahine 120/80 120/80", "1e309 12.5.3 ००", "x² ½ 12",
]


def _texts():
    out = [(vt, text) for vt, text, _ in PARSER_CASES]
    out += [(c["visit_type"], c["text"]) for _, c in LANG_CASES]
    out += [(c["visit_type"], c["text"]) for c in json.loads((ROOT / "scripts" / "hinglish_cases.json").read_text("utf-8"))]
    out += [(vt, t) for t in EXTRA for vt in VISIT_TYPES]
    rng = random.Random(11)
    for _ in range(1500):  # the robustness test's random speech
        words = [rng.choice(VOCAB) if rng.random() < .6 else rng.choice(NUMBERS) for _ in range(rng.randint(0, 25))]
        out += [(vt, rng.choice([" ", "", ", "]).join(words)) for vt in VISIT_TYPES]
    return out


POOL = ["150", " 150 ", "abc", 150, 150.5, -3, 0, "", None, [], ["bleeding", "x"], "bleeding", True, False, "true", "TRUE",
        "haan", "हाँ", "yes", "1", "2026-12-15", "20261215", "2026-02-30", "2026-2-3", "nil", "2+", "3+", "Td1", "Td-Booster",
        "M", "F", "1_000", "nan", "1e2", "१५०", "१२.५", 7.25, 2.5, 3.5, 0.05, -0.04, 11.5, 12.49, 6.95, "  Sunita  ", "x" * 100,
        {"a": 1}, "it's", 'say "hi"', 30, 59, 60, 61, 6, 5, 24, 140, 90, 110, 7, 10, 11, 4.9, 17, 36]
FLAG_CASES = [  # one per risk flag, so the hard-coded messages in rules.js stay checked
    ("anc", {"bp_systolic": 150, "bp_diastolic": 115, "urine_albumin": "3+"}),
    ("anc", {"bp_systolic": 150, "bp_diastolic": 95, "urine_albumin": "2+"}),
    ("anc", {"bp_systolic": 150, "hb_g_dl": 4.9, "danger_signs": ["fever"], "age_years": 17, "months_pregnant": 5}),
    ("anc", {"hb_g_dl": 6.5, "age_years": 40}), ("anc", {"hb_g_dl": 8}), ("anc", {"hb_g_dl": 10.5}),
    ("child", {"sex": "F", "age_months": 24, "weight_kg": 7.9}), ("child", {"sex": "M", "age_months": 12, "weight_kg": 7.5}),
    ("child", {"oedema": True, "muac_cm": 11, "age_months": 24}), ("child", {"muac_cm": 12, "age_months": 24}),
    ("child", {"muac_cm": 11, "age_months": 3}), ("child", {"sex": "M", "age_months": 61, "weight_kg": 5}),
]


def _raws():
    rng = random.Random(5)
    out = list(FLAG_CASES)
    for _ in range(600):
        vt = rng.choice(list(VISIT_TYPES))
        keys = [f["key"] for f in VISIT_TYPES[vt]["fields"]]
        out.append((vt, {k: rng.choice(POOL) for k in rng.sample(keys, rng.randint(1, len(keys)))}))
    return out


def _same(a, b) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return float(a) == float(b) or (a != a and b != b)  # JS prints 3.16e17 in full; Python reads that as an exact int
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(map(_same, a, b))
    return type(a) is type(b) and a == b


def test_rules_js_matches_python(tmp_path):
    cases = [(vt, text, TODAYS[i % len(TODAYS)]) for i, (vt, text) in enumerate(_texts())]
    raws = []
    for vt, raw in _raws():
        try:
            raws.append((vt, raw, _review(vt, raw)))
        except OverflowError:  # Python's own crash on round(inf); not a case the phone must copy
            continue
    inp, outp = tmp_path / "in.json", tmp_path / "out.json"
    inp.write_text(json.dumps({"data": rules_data(), "extract": [(vt, t, d.isoformat()) for vt, t, d in cases],
                               "review": [(vt, raw) for vt, raw, _ in raws]}, ensure_ascii=False), "utf-8")
    subprocess.run(["node", str(ROOT / "tests" / "rules_parity.js"), str(inp), str(outp)], check=True, timeout=300)
    js = json.loads(outp.read_text("utf-8"))

    diffs = []
    for (vt, text, today), got, nums in zip(cases, js["extract"], js["numbers"]):
        want = parser.extract(vt, text, today)
        want = {**want, "review": _review(vt, want["fields"])}
        if not _same(want, got):
            diffs.append(("extract", vt, text, today.isoformat(), want, got))
        want_nums = [t.num for t in parser.tokenize(text) if t.num is not None]
        if not _same(want_nums, nums):
            diffs.append(("numbers", vt, text, want_nums, nums))
    for (vt, raw, want), got in zip(raws, js["review"]):
        if not _same(want, got):
            diffs.append(("review", vt, raw, want, got))
    assert not diffs, f"{len(diffs)} differences, first ones:\n" + "\n".join(map(repr, diffs[:5]))

    codes = set(re.findall(r'flag\("\w+", "(\w+)"', (ROOT / "app" / "risk.py").read_text("utf-8")))
    seen = {f["code"] for _, _, r in raws for f in r["flags"]}
    assert codes <= seen, f"no parity case raises {codes - seen}"
    assert len(cases) > 3000 and len(raws) > 500
