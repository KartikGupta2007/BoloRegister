"""Garbled, cut-off or nonsense speech must never crash extraction or validation."""
import random
from datetime import date

from app.parser import NUM_WORDS, extract
from app.risk import clean_fields, risk_flags
from app.schemas import DANGER_SIGNS_ANC, VISIT_TYPES, lexicon_words

TODAY = date(2026, 11, 28)
VOCAB = sorted({w for vt in VISIT_TYPES.values() for f in vt["fields"]
                for key in ("before", "after", "phrases") for w in f.get(key, [])}
               | {p for s in DANGER_SIGNS_ANC.values() for p in s["phrases"]}
               | set(NUM_WORDS) | set(lexicon_words("negation")) | set(lexicon_words("units.days"))
               | set(lexicon_words("month_names")) | {"/", ",", ".", "-", "+", "nahi", "by", "बटा", "दिन", "बाद", "days", "later"})
NUMBERS = ["0", "1", "2", "7", "31", "32", "58", "9.5", "120", "999999999999", "1e309", "-5", "12.5.3", "००", "௫௮", "..", "1/0", "/80"]


def test_random_speech_never_crashes():
    rng = random.Random(7)
    for _ in range(1500):
        words = [rng.choice(VOCAB) if rng.random() < .6 else rng.choice(NUMBERS) for _ in range(rng.randint(0, 25))]
        text = rng.choice([" ", "", ", "]).join(words)
        for vt in VISIT_TYPES:
            fields, _ = clean_fields(vt, extract(vt, text, TODAY)["fields"])
            risk_flags(vt, fields)


def test_edge_inputs():
    for text in ["", " ", "????", "नहीं नहीं नहीं", "बीपी / / 80", "999999999 दिन बाद", "next visit in 99999999999 days",
                 "बटा", "120 बटा", "साढ़े", "point", "एक सौ", "9 किलो ग्राम", "जन्म 31 फरवरी 2025", "‍‌"]:
        for vt in VISIT_TYPES:
            extract(vt, text, TODAY)
