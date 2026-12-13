"""Visit types and their register fields. Parser, LLM schema, validation and UI all read this file.

Hindi, Hinglish and English keywords live inline below. Other Indian languages add theirs from
app/lexicon/<lang>.json, merged in at import (see _merge_lexicons).

Keyword conventions (matched after normalisation, see parser.normalise):
  before: words that come BEFORE the number  ("वजन 58", "bp 120/80")
  after:  unit words that come AFTER the number ("58 किलो", "7 महीने")
"""

import json
from pathlib import Path

DANGER_SIGNS_ANC = {
    "bleeding": {"hi": "खून आना", "en": "Bleeding",
                 "phrases": ["खून आ", "खून बह", "ब्लीडिंग", "रक्तस्राव", "bleeding", "khoon aa", "khun aa", "blood aa"]},
    "swelling": {"hi": "हाथ-पैर/चेहरे पर सूजन", "en": "Swelling (face/hands)",
                 "phrases": ["सूजन", "सुजन", "स्वेलिंग", "swelling", "sujan", "soojan"]},
    "headache": {"hi": "तेज़ सिरदर्द", "en": "Severe headache",
                 "phrases": ["सिरदर्द", "सिर दर्द", "सर दर्द", "सिर में दर्द", "हेडेक", "सिर में तेज़ दर्द", "सिर में बहुत दर्द",
                             "सर में बहुत दर्द", "sir me bahut dard", "headache", "sir dard",
                             "sar dard", "sir me dard", "sir mein dard"]},
    "blurred_vision": {"hi": "धुंधला दिखना", "en": "Blurred vision",
                       "phrases": ["धुंधला", "धुंधलापन", "blurred", "dhundhla", "dhundla"]},
    "fever": {"hi": "बुखार", "en": "Fever", "phrases": ["बुखार", "फीवर", "fever", "bukhar", "bukhaar"]},
    "convulsions": {"hi": "दौरे/झटके", "en": "Convulsions",
                    "phrases": ["दौरे", "दौरा", "झटके", "convulsion", "fits", "daure", "jhatke"]},
    "reduced_movement": {"hi": "बच्चे की हलचल कम", "en": "Reduced foetal movement",
                         "phrases": ["हलचल कम", "हिलना कम", "कम हिल", "movement kam", "hilna kam", "halchal kam",
                                     "reduced movement"]},
}

VISIT_TYPES = {
    "anc": {
        "label_hi": "गर्भवती महिला जाँच (ANC)",
        "label_en": "Antenatal home visit",
        "role": "asha",
        "fields": [
            {"key": "name", "type": "text", "hi": "नाम", "en": "Woman's name", "required": True,
             "before": ["नाम", "naam", "name", "महिला", "mahila"]},
            {"key": "husband_name", "type": "text", "hi": "पति का नाम", "en": "Husband's name", "required": True,  # tells two Poojas apart
             "before": ["पति", "pati", "husband"]},
            {"key": "age_years", "type": "int", "hi": "उम्र", "en": "Age", "unit": "years", "min": 13, "max": 55,
             "before": ["उम्र", "आयु", "umar", "umr", "age"], "after": ["साल", "वर्ष", "saal", "sal", "years", "year"]},
            {"key": "months_pregnant", "type": "int", "hi": "गर्भ का महीना", "en": "Months pregnant",
             "unit": "months", "min": 1, "max": 10, "required": True,
             "before": ["महीना", "month"], "after": ["महीने", "महीना", "माह", "मंथ", "mahine", "mahina", "month", "months"]},
            {"key": "weight_kg", "type": "float", "hi": "वजन", "en": "Weight", "unit": "kg", "min": 25, "max": 150,
             "before": ["वजन", "वेट", "wajan", "vajan", "wazan", "weight"],
             "after": ["किलो", "केजी", "kg", "kilo", "kilogram"]},
            {"key": "bp_systolic", "type": "int", "hi": "बीपी (ऊपर)", "en": "BP systolic", "unit": "mmHg",
             "min": 60, "max": 250, "before": ["ऊपर", "upar", "upper", "systolic", "सिस्टोलिक"]},
            {"key": "bp_diastolic", "type": "int", "hi": "बीपी (नीचे)", "en": "BP diastolic", "unit": "mmHg",
             "min": 30, "max": 160, "before": ["नीचे", "neeche", "niche", "lower", "diastolic", "डायस्टोलिक"]},
            {"key": "hb_g_dl", "type": "float", "hi": "हीमोग्लोबिन (Hb)", "en": "Haemoglobin", "unit": "g/dL",
             "min": 2, "max": 20,
             "before": ["एचबी", "हीमोग्लोबिन", "हिमोग्लोबिन", "खून", "hb", "hemoglobin", "haemoglobin", "khoon", "khun"]},
            {"key": "urine_albumin", "type": "enum", "hi": "पेशाब में एल्ब्यूमिन", "en": "Urine albumin",
             "options": ["nil", "trace", "1+", "2+", "3+", "4+"],
             "before": ["एल्ब्यूमिन", "एल्बुमिन", "अल्बुमिन", "प्रोटीन", "पेशाब", "albumin", "protein", "urine", "peshab"]},
            {"key": "td_dose", "type": "enum", "hi": "टीडी टीका", "en": "Td vaccine dose",
             "options": ["Td1", "Td2", "Td-Booster"],
             "before": ["टीटी", "टीडी", "टिटनेस", "टेटनस", "टीका", "टिका", "tt", "td", "tetanus", "tika", "teeka"]},
            {"key": "ifa_tablets", "type": "int", "hi": "आयरन (IFA) गोलियाँ दीं", "en": "IFA tablets given",
             "min": 0, "max": 400,
             "before": ["आयरन", "आईएफए", "iron", "ifa"], "after": ["गोली", "गोलियां", "गोलियाँ", "टैबलेट", "टेबलेट", "goli", "goliyan",
                                                             "tablet", "tablets"]},
            {"key": "calcium_tablets", "type": "int", "hi": "कैल्शियम गोलियाँ दीं", "en": "Calcium tablets given",
             "min": 0, "max": 800, "before": ["कैल्शियम", "कैल्सियम", "calcium"]},
            {"key": "danger_signs", "type": "multi", "hi": "खतरे के लक्षण", "en": "Danger signs",
             "options": list(DANGER_SIGNS_ANC)},
            {"key": "next_visit", "type": "date", "hi": "अगली विज़िट", "en": "Next visit date",
             "before": ["अगली", "अगला", "नेक्स्ट", "agli", "agla", "next"], "after": ["तारीख", "तारीख़", "डेट", "tarikh", "tareekh", "date"]},
        ],
    },
    "child": {
        "label_hi": "बच्चे का वजन व पोषण (Growth)",
        "label_en": "Child growth monitoring",
        "role": "aww",
        "fields": [
            {"key": "name", "type": "text", "hi": "बच्चे का नाम", "en": "Child's name", "required": True,
             "before": ["नाम", "naam", "name", "बच्चा", "बच्ची", "bachcha", "bacha", "baccha", "bachchi"]},
            {"key": "mother_name", "type": "text", "hi": "माँ का नाम", "en": "Mother's name", "required": True,  # tells two Aaravs apart
             "before": ["माँ", "मां", "माता", "maa", "ma", "mother", "mata"]},
            {"key": "sex", "type": "enum", "hi": "लिंग", "en": "Sex", "options": ["M", "F"]},
            {"key": "age_months", "type": "int", "hi": "उम्र (महीने)", "en": "Age", "unit": "months",
             "min": 0, "max": 72, "required": True,
             "phrases": ["उम्र", "आयु", "umar", "umr", "umra", "age"]},  # stop words: "पूजा, उम्र 3 साल" isn't a name
            {"key": "weight_kg", "type": "float", "hi": "वजन", "en": "Weight", "unit": "kg", "min": 1, "max": 30,
             "required": True,
             "before": ["वजन", "वेट", "wajan", "vajan", "wazan", "weight"],
             "after": ["किलो", "केजी", "kg", "kilo", "kilogram"]},
            {"key": "height_cm", "type": "float", "hi": "लंबाई/ऊँचाई", "en": "Height/length", "unit": "cm",
             "min": 40, "max": 130,
             "before": ["लंबाई", "लम्बाई", "ऊंचाई", "हाइट", "lambai", "height", "length", "unchai"],
             "after": ["सेंटीमीटर", "सेमी", "cm", "centimeter", "centimetre"]},
            {"key": "muac_cm", "type": "float", "hi": "बांह का घेरा (MUAC)", "en": "MUAC", "unit": "cm",
             "min": 6, "max": 25,
             "before": ["एमयूएसी", "मुआक", "बांह", "बाजू", "muac", "baanh", "banh", "arm"]},
            {"key": "oedema", "type": "bool", "hi": "दोनों पैरों में सूजन", "en": "Bilateral pitting oedema",
             "phrases": ["पैरों में सूजन", "पैर में सूजन", "पैरों पर सूजन", "सूजन", "oedema", "edema", "swelling",
                         "pairon me sujan", "sujan"]},
            {"key": "thr_given", "type": "bool", "hi": "टीएचआर/पोषाहार दिया", "en": "Take-home ration given",
             "phrases": ["टीएचआर", "पोषाहार", "राशन", "पंजीरी", "thr", "ration", "poshahar", "panjiri"]},
            {"key": "next_visit", "type": "date", "hi": "अगली विज़िट", "en": "Next visit date",
             "before": ["अगली", "अगला", "नेक्स्ट", "agli", "agla", "next"], "after": ["तारीख", "तारीख़", "tarikh", "tareekh", "date"]},
        ],
    },
}


LEXICONS = {p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((Path(__file__).parent / "lexicon").glob("*.json"))}

# field key -> {slot: [lexicon paths]}. "child.name" applies only to the child register's name field.
_FIELD_SOURCES = {
    "name": {"before": ["keywords.name"]},
    "child.name": {"before": ["keywords.child"]},
    "husband_name": {"before": ["keywords.husband_name"]},
    "mother_name": {"before": ["keywords.mother_name"]},
    "age_years": {"before": ["keywords.age"], "after": ["units.years"]},
    "months_pregnant": {"before": ["keywords.months_pregnant"], "after": ["units.months"]},
    "weight_kg": {"before": ["keywords.weight"], "after": ["units.kg"]},
    "bp_systolic": {"before": ["keywords.bp_upper"]},
    "bp_diastolic": {"before": ["keywords.bp_lower"]},
    "hb_g_dl": {"before": ["keywords.hb"]},
    "urine_albumin": {"before": ["keywords.albumin"]},
    "td_dose": {"before": ["keywords.td"]},
    "ifa_tablets": {"before": ["keywords.ifa"], "after": ["units.tablets"]},
    "calcium_tablets": {"before": ["keywords.calcium"]},
    "next_visit": {"before": ["keywords.next_visit"], "after": ["units.date"]},
    "height_cm": {"before": ["keywords.height"], "after": ["units.cm"]},
    "muac_cm": {"before": ["keywords.muac"]},
    "oedema": {"phrases": ["phrases.oedema"]},
    "thr_given": {"phrases": ["phrases.thr_given"]},
}


def lexicon_words(path: str) -> list:
    """All languages' entries for a dotted lexicon path, e.g. "units.kg"."""
    out = []
    for lx in LEXICONS.values():
        node = lx
        for part in path.split("."):
            node = node.get(part, {}) if isinstance(node, dict) else {}
        out += node if isinstance(node, list) else []
    return out


def _merge_lexicons():
    for vt, spec in VISIT_TYPES.items():
        for f in spec["fields"]:
            for key in (f["key"], f"{vt}.{f['key']}"):
                for slot, paths in _FIELD_SOURCES.get(key, {}).items():
                    f.setdefault(slot, [])
                    f[slot] += [w for p in paths for w in lexicon_words(p)]
    for sign, spec in DANGER_SIGNS_ANC.items():
        spec["phrases"] += lexicon_words(f"phrases.{sign}")


_merge_lexicons()


def rules_data() -> dict:
    """The parser's and risk checks' tables for static/rules.js, which runs the same rules on the phone offline.
    Only data goes over; the logic is ported. tests/test_rules_js.py checks both give the same answers."""
    from . import parser as p, risk, who_wfa  # here, not at the top: parser imports this module

    sets = {"kilo": p._KILO, "gram": p._GRAM, "point": p._POINT, "correction": p.CORRECTION, "disfluency": p._DISFLUENCY,
            "bp_keys": p._BP_KEYS, "bp_sep": p._BP_SEP, "fillers": p.FILLERS, "possessive": p._POSSESSIVE,
            "child_words": p._CHILD_WORDS, "naam": p._NAAM, "birth": p._BIRTH, "year_units": p._YEAR_UNITS,
            "month_units": p._MONTH_UNITS, "day_words": p._DAY_WORDS, "later": p._LATER, "later_before": p._LATER_BEFORE,
            "days_later": p._DAYS_LATER}
    return {
        "visit_types": VISIT_TYPES, "danger_signs": DANGER_SIGNS_ANC, "wfa": who_wfa.WFA, "albumin_rank": risk.ALBUMIN_RANK,
        "digits": {chr(k): v for k, v in p._DIGITS.items()}, "num_words": p.NUM_WORDS, "en_units": p._EN_UNITS,
        "en_teens": p._EN_TEENS, "en_tens": p._EN_TENS, "fraction_prefix": p._FRACTION_PREFIX, "td_ordinal": p._TD_ORDINAL,
        "sex": p._SEX, "alb_words": p._ALB_WORDS, "months": p._MONTHS, "next_week": p._NEXT_WEEK,
        **{k: sorted(v) for k, v in sets.items()},
        # Python regex source; rules.js swaps \s and \S for Python's whitespace set, the rest is valid JS as is
        "neg_after": p._NEG_AFTER.pattern, "neg_before": p._NEG_BEFORE.pattern,
        "neg_suffix": p._NEG_SUFFIX.pattern if p._NEG_SUFFIX else None,
    }


def public_schemas() -> dict:
    """What the frontend needs: labels, types, units, options. No keyword lists."""
    out = {}
    for vt, spec in VISIT_TYPES.items():
        fields = []
        for f in spec["fields"]:
            pub = {k: f[k] for k in ("key", "type", "hi", "en", "unit", "min", "max", "options", "required") if k in f}
            if f["key"] == "danger_signs":
                pub["option_labels"] = {k: {"hi": v["hi"], "en": v["en"]} for k, v in DANGER_SIGNS_ANC.items()}
            fields.append(pub)
        out[vt] = {"label_hi": spec["label_hi"], "label_en": spec["label_en"], "role": spec["role"], "fields": fields}
    return out


def numeric_field(visit_type: str, key: str) -> bool:
    return any(f["key"] == key and f["type"] in ("int", "float") for f in VISIT_TYPES[visit_type]["fields"])
