from datetime import date

import pytest

from app.parser import extract
from app.risk import clean_fields, risk_flags

TODAY = date(2026, 11, 28)

CASES = [
    ("anc", "सुनीता, 7 महीने, बीपी 120/80, वजन 58, टीटी 2 लग गया",
     {"name": "सुनीता", "months_pregnant": 7, "bp_systolic": 120, "bp_diastolic": 80, "weight_kg": 58,
      "td_dose": "Td2"}),
    ("anc", "Sunita Devi pati ka naam Ramesh 24 saal 7 mahine wajan 58 nahi 56 bp 150 by 100 hb saadhe nau "
            "tt doosra agli visit 15 tarikh sujan hai sir dard nahi",
     {"name": "Sunita Devi", "husband_name": "Ramesh", "age_years": 24, "months_pregnant": 7, "weight_kg": 56,
      "bp_systolic": 150, "bp_diastolic": 100, "hb_g_dl": 9.5, "td_dose": "Td2", "next_visit": "2026-12-15",
      "danger_signs": ["swelling"]}),
    ("anc", "रीना उम्र 32 साल छह महीने वजन अट्ठावन किलो खून की कमी 8 आयरन की 30 गोली दी अगली विज़िट 5 दिसंबर "
            "कोई सूजन नहीं",
     {"name": "रीना", "age_years": 32, "months_pregnant": 6, "weight_kg": 58, "hb_g_dl": 8, "ifa_tablets": 30,
      "next_visit": "2026-12-05"}),
    ("anc", "बीपी एक सौ चालीस बटा नब्बे, हीमोग्लोबिन दस point पांच, खून आ रहा है",
     {"bp_systolic": 140, "bp_diastolic": 90, "hb_g_dl": 10.5, "danger_signs": ["bleeding"]}),
    ("child", "राहुल 2 साल का लड़का माँ का नाम पूजा वजन 9.5 किलो लंबाई 82 सेमी MUAC 11 पैरों में सूजन नहीं "
              "टीएचआर दिया",
     {"name": "राहुल", "mother_name": "पूजा", "sex": "M", "age_months": 24, "weight_kg": 9.5, "height_cm": 82,
      "muac_cm": 11, "thr_given": True}),
    ("child", "bachchi Anjali dedh saal ki weight 8 kilo muac 12.2 ration diya next visit 10 din baad",
     {"name": "Anjali", "sex": "F", "age_months": 18, "weight_kg": 8, "muac_cm": 12.2, "thr_given": True,
      "next_visit": "2026-12-08"}),
]


@pytest.mark.parametrize("visit_type,utterance,expected", CASES)
def test_extract(visit_type, utterance, expected):
    fields, problems = clean_fields(visit_type, extract(visit_type, utterance, TODAY)["fields"])
    assert problems == []
    assert fields == expected


def test_pre_eclampsia_and_underweight_flags():
    f = extract("anc", "बीपी 150/100 पेशाब में एल्ब्यूमिन 2 प्लस", TODAY)["fields"]
    assert f["urine_albumin"] == "2+"
    assert "pre_eclampsia" in {x["code"] for x in risk_flags("anc", clean_fields("anc", f)[0])}
    # WHO weight-for-age: girl, 24 months, 7.9 kg is below -3 SD (8.1)
    assert "underweight_severe" in {x["code"] for x in risk_flags("child", {"sex": "F", "age_months": 24, "weight_kg": 7.9})}


def test_negated_danger_sign_is_not_recorded():
    assert "danger_signs" not in extract("anc", "सूजन नहीं है, सिरदर्द नहीं", TODAY)["fields"]


def test_risk_flags():
    codes = {f["code"] for f in risk_flags("anc", {"bp_systolic": 150, "bp_diastolic": 95, "hb_g_dl": 6.5,
                                                    "age_years": 17, "months_pregnant": 3})}
    assert codes == {"high_bp", "severe_anaemia", "age_risk"}
    assert {f["code"] for f in risk_flags("child", {"age_months": 24, "muac_cm": 11.0})} == {"sam_muac"}
    assert {f["code"] for f in risk_flags("child", {"age_months": 24, "muac_cm": 12.0})} == {"mam_muac"}


def test_out_of_range_values_are_rejected():
    fields, problems = clean_fields("anc", {"weight_kg": 580, "bp_systolic": "abc"})
    assert fields == {} and len(problems) == 2
