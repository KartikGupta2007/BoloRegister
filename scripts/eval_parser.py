"""Score the keyless rule parser on the 25 utterances in research/domain.md §5.

Those utterances and their expected values were written by a separate research pass, not tuned against this
parser, so this is a fair held-out check. Field-level: a field counts as correct only if the value matches.

  python scripts/eval_parser.py [-v]
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.parser import extract  # noqa: E402
from app.risk import clean_fields  # noqa: E402

KEY_MAP = {"woman_name": "name", "child_name": "name", "pregnancy_month": "months_pregnant",
           "ifa_tablets_given": "ifa_tablets", "next_visit_date": "next_visit", "bilateral_oedema": "oedema",
           "age_years": "age_years", "calcium_tablets_given": "calcium_tablets"}
# research doc names some danger signs differently; map to this app's option keys
SIGN_MAP = {"swelling_face_hands": ["swelling"], "reduced_fetal_movement": ["reduced_movement"],
            "severe_headache_blurred_vision": ["headache", "blurred_vision"]}
VALUE_MAP = {("td_dose", "TdB"): "Td-Booster"}
IGNORE = {"flags", "missing_required", "illness_signs", "feeding", "vaccines_given",
          "gestation_weeks", "dob", "thr_given"}


def cases(md: str):
    section = None
    for block in re.split(r"\n(?=\*\*[AC]\d+\*\*)", md):
        if "### 5.1" in block:
            section = "anc"
        m = re.search(r"^> (.+)$", block, re.M)
        j = re.search(r"```json\n(.+?)\n```", block, re.S)
        tag = re.match(r"\*\*([AC]\d+)\*\*", block)
        if m and j and tag:
            yield tag.group(1), ("anc" if tag.group(1).startswith("A") else "child"), m.group(1).strip(), json.loads(j.group(1))


def main():
    verbose = "-v" in sys.argv
    md = (Path(__file__).resolve().parents[1] / "research" / "domain.md").read_text(encoding="utf-8")
    total = correct = extra = 0
    for tag, vt, text, exp in cases(md):
        got, _ = clean_fields(vt, extract(vt, text, date(2026, 11, 28))["fields"])
        want = {}
        for k, v in exp.items():
            if k in IGNORE:
                continue
            k = KEY_MAP.get(k, k)
            if k == "danger_signs":
                v = [x for sign in v for x in SIGN_MAP.get(sign, [sign])]
            want[k] = v if isinstance(v, list) else VALUE_MAP.get((k, v), v)
        misses = []
        for k, v in want.items():
            total += 1
            g = got.get(k)
            ok = (sorted(g or []) == sorted(v)) if isinstance(v, list) else (
                g == v or (isinstance(v, (int, float)) and isinstance(g, (int, float)) and abs(g - v) < 0.051))
            correct += ok
            if not ok:
                misses.append(f"{k}: want {v!r} got {g!r}")
        wrong_extra = [k for k in got if k not in want]
        extra += len(wrong_extra)
        if verbose or misses:
            print(f"{tag} [{vt}] {text}\n   {'; '.join(misses) or 'all correct'}"
                  + (f"   | extra: {wrong_extra}" if wrong_extra else ""))
    print(f"\nfield accuracy: {correct}/{total} = {100 * correct / total:.1f}%   extra fields not expected: {extra}")


if __name__ == "__main__":
    main()
