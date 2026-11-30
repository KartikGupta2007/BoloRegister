"""Field validation and risk flags. Deterministic on purpose: the LLM may extract, but never decides risk."""
from datetime import date

from .schemas import VISIT_TYPES
from .who_wfa import WFA

ALBUMIN_RANK = {"nil": 0, "trace": 1, "1+": 2, "2+": 3, "3+": 4, "4+": 5}


def clean_fields(visit_type: str, raw: dict) -> tuple[dict, list[str]]:
    """Coerce and range-check fields against the schema. Returns (clean, problems). Unknown keys are dropped."""
    clean, problems = {}, []
    for f in VISIT_TYPES[visit_type]["fields"]:
        key, val = f["key"], raw.get(f["key"])
        if val in (None, "", []):
            continue
        try:
            if f["type"] == "int":
                val = int(round(float(val)))
            elif f["type"] == "float":
                val = round(float(val), 1)
            elif f["type"] == "text":
                val = str(val).strip()[:80]
            elif f["type"] == "bool":
                val = val if isinstance(val, bool) else str(val).lower() in ("true", "1", "yes", "haan", "हाँ")
            elif f["type"] == "enum":
                if val not in f["options"]:
                    raise ValueError
            elif f["type"] == "multi":
                val = [v for v in val if v in f["options"]] if isinstance(val, list) else []
            elif f["type"] == "date":
                val = date.fromisoformat(str(val)).isoformat()
        except (TypeError, ValueError):
            problems.append(f"{key}: could not read '{raw.get(key)}'")
            continue
        if f["type"] in ("int", "float") and not (f["min"] <= val <= f["max"]):
            problems.append(f"{key}: {val} is outside {f['min']}–{f['max']} {f.get('unit', '')}".strip())
            continue
        clean[key] = val
    return clean, problems


def missing_required(visit_type: str, fields: dict) -> list[str]:
    return [f["key"] for f in VISIT_TYPES[visit_type]["fields"] if f.get("required") and f["key"] not in fields]


def flag(level: str, code: str, hi: str, en: str) -> dict:
    return {"level": level, "code": code, "hi": hi, "en": en}


def risk_flags(visit_type: str, f: dict) -> list[dict]:
    flags = []
    if visit_type == "anc":
        # Thresholds: MoHFW CHO ANC module, PMSMA high-risk criteria (sources in research/domain.md §2)
        sys_, dia = f.get("bp_systolic"), f.get("bp_diastolic")
        alb = ALBUMIN_RANK.get(f.get("urine_albumin"), -1)
        htn = (sys_ is not None and sys_ >= 140) or (dia is not None and dia >= 90)
        if dia is not None and dia >= 110 and alb >= ALBUMIN_RANK["3+"]:
            flags.append(flag("high", "severe_pre_eclampsia", "गंभीर प्री-एक्लेम्पसिया — तुरंत FRU भेजें",
                              "Severe pre-eclampsia (diastolic ≥110 + albumin 3+): urgent FRU referral"))
        elif htn and alb >= ALBUMIN_RANK["2+"]:
            flags.append(flag("high", "pre_eclampsia", "प्री-एक्लेम्पसिया (बीपी ≥140/90 + एल्ब्यूमिन 2+) — तुरंत PHC रेफ़र करें",
                              "Pre-eclampsia (BP ≥140/90 + albumin ≥2+): refer to PHC-MO now"))
        elif htn:
            flags.append(flag("high", "high_bp", "बीपी ज़्यादा (≥140/90) — दोबारा नापें, PHC रेफ़र करें",
                              "High BP (≥140/90): re-measure, refer to PHC-MO"))
        hb = f.get("hb_g_dl")
        if hb is not None and hb < 5:
            flags.append(flag("high", "very_severe_anaemia", "बहुत गंभीर खून की कमी (Hb <5) — तुरंत भर्ती",
                              "Very severe anaemia (Hb <5): hospitalise immediately"))
        elif hb is not None and hb < 7:
            flags.append(flag("high", "severe_anaemia", "गंभीर खून की कमी (Hb <7) — हाई-रिस्क, FRU रेफ़र करें",
                              "Severe anaemia (Hb <7): high-risk pregnancy, refer to FRU"))
        elif hb is not None and hb < 10:
            flags.append(flag("medium", "moderate_anaemia", "मध्यम खून की कमी (Hb 7–9.9) — रोज़ 2 IFA, हर महीने Hb जाँच",
                              "Moderate anaemia (Hb 7–9.9): 2 IFA daily, re-test Hb monthly"))
        elif hb is not None and hb < 11:
            flags.append(flag("medium", "mild_anaemia", "हल्की खून की कमी (Hb 10–10.9) — रोज़ 2 IFA",
                              "Mild anaemia (Hb 10–10.9): 2 IFA daily"))
        if f.get("danger_signs"):
            flags.append(flag("high", "danger_signs", "खतरे के लक्षण — तुरंत अस्पताल भेजें",
                              "Danger signs present: send to hospital now"))
        age = f.get("age_years")
        if age is not None and (age < 18 or age > 35):
            flags.append(flag("medium", "age_risk", "उम्र <18 या >35 — हाई-रिस्क प्रेग्नेंसी",
                              "Age <18 or >35: high-risk pregnancy"))
        if f.get("months_pregnant", 0) >= 4 and "td_dose" not in f:
            flags.append(flag("low", "td_pending", "टीडी टीका दर्ज नहीं", "Td dose not recorded"))
    elif visit_type == "child":
        muac, age = f.get("muac_cm"), f.get("age_months")
        w, sex = f.get("weight_kg"), f.get("sex")
        if w is not None and sex in WFA and age is not None and 0 <= age <= 60:  # WHO standards stop at 60 months
            minus3, minus2 = WFA[sex][age]
            if w < minus3:
                flags.append(flag("high", "underweight_severe", "बहुत कम वजन (−3 SD से नीचे) — PHC जाँच, 6 माह से छोटा हो तो NRC",
                                  "Severely underweight (WAZ < −3): PHC screening in 3–5 days; under 6 months refer to NRC"))
            elif w < minus2:
                flags.append(flag("medium", "underweight_moderate", "कम वजन (−2 SD से नीचे) — पूरक पोषण, हर 15 दिन विज़िट",
                                  "Moderately underweight (WAZ < −2): supplementary nutrition, fortnightly visits"))
        in_muac_age = age is None or 6 <= age <= 59  # MUAC cut-offs apply to 6–59 months
        if f.get("oedema"):
            flags.append(flag("high", "sam_oedema", "दोनों पैरों में सूजन — गंभीर कुपोषण (SAM), NRC रेफ़र करें",
                              "Bilateral oedema: SAM, refer to NRC"))
        if muac is not None and in_muac_age and muac < 11.5:
            flags.append(flag("high", "sam_muac", "MUAC <11.5 सेमी — गंभीर कुपोषण (SAM), NRC रेफ़र करें",
                              "MUAC <11.5 cm: SAM, refer to NRC"))
        elif muac is not None and in_muac_age and muac < 12.5:
            flags.append(flag("medium", "mam_muac", "MUAC 11.5–12.5 सेमी — मध्यम कुपोषण (MAM)",
                              "MUAC 11.5–12.5 cm: MAM, extra nutrition and follow-up"))
    return flags
