"""Every UI language: translations complete, and every sample sentence parses to the expected fields."""
import json
import os
import re
from datetime import date
from pathlib import Path

import pytest

from app.parser import extract
from app.risk import clean_fields

ROOT = Path(__file__).resolve().parents[1]
I18N = ROOT / "static" / "i18n"
CASES_DIR = Path(__file__).parent / "lang_cases"
TODAY = date(2026, 11, 28)
ONLY = set(filter(None, os.getenv("TEST_LANGS", "").split(",")))  # e.g. TEST_LANGS=ta,te
LANGS = sorted(p.stem for p in I18N.glob("*.json") if not ONLY or p.stem in ONLY)


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


EN = _load(I18N / "en.json")
CASES = [(p.stem, c) for p in sorted(CASES_DIR.glob("*.json")) if not ONLY or p.stem in ONLY for c in _load(p)]


@pytest.mark.parametrize("lang", LANGS)
def test_translation_complete(lang):
    t = _load(I18N / f"{lang}.json")
    assert set(t) == set(EN), f"missing: {set(EN) - set(t)}, extra: {set(t) - set(EN)}"
    for k, v in EN.items():
        if isinstance(v, str):
            assert sorted(re.findall(r"\{\w+\}", t[k])) == sorted(re.findall(r"\{\w+\}", v)), k
            assert t[k].strip(), k
        else:
            assert isinstance(t[k], list) and len(t[k]) == len(v), k


@pytest.mark.parametrize("lang", LANGS)
def test_every_sample_has_a_case(lang):
    t = _load(I18N / f"{lang}.json")
    tested = {c["text"] for code, c in CASES if code == lang}
    for vt in ("anc", "child"):
        for s in t[f"samples.{vt}"]:
            assert s in tested, f"{lang} sample has no case in tests/lang_cases/{lang}.json: {s}"


@pytest.mark.parametrize("lang,case", CASES, ids=[f"{lang}-{i}" for i, (lang, _) in enumerate(CASES)])
def test_case_parses(lang, case):
    fields, problems = clean_fields(case["visit_type"], extract(case["visit_type"], case["text"], TODAY)["fields"])
    assert problems == []
    assert fields == case["expect"]
