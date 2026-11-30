# Domain research: voice-filled visit registers (ANC + child growth)

Researched 28 Nov 2026 for the "Build for Bharat" prototype. Covers two visit types:

1. **ASHA/ANM antenatal care (ANC) visit** for a pregnant woman (PW).
2. **Anganwadi growth-monitoring visit** for a child aged 0–6 years.

Every threshold below links to its source. Most sources are MoHFW, NHSRC, MoWCD or WHO documents. Where official documents disagree, the conflict is listed in [Section 6](#6-conflicts-and-surprises).

## Source key

These short tags are used in the tables. Each one is a link.

| Tag | Document |
|---|---|
| [CHO-ANC] | [NHSRC/MoHFW, *Care During Pregnancy and Childbirth: Training Manual for CHO at AB-HWC* (2021)](https://nhsrcindia.org/sites/default/files/2021-12/Care%20During%20Pregnancy%20and%20Childbirth%20Training%20Manual%20for%20CHO%20at%20AB-HWC.pdf) |
| [PMSMA-HRC] | [PMSMA, *High Risk Conditions in Pregnancy* (MoHFW PMSMA portal)](https://pmsma.mohfw.gov.in/wp-content/uploads/2016/10/High-Risk-Conditions-in-preg-modified-Final.pdf) |
| [PMSMA-OG] | [MoHFW, *PMSMA Operational Guidelines* (2016)](https://nhm.gov.in/images/pdf/programmes/maternal-health/guidelines/Pradhan_Mantri_Surakshit_Matritva_Abhiyan.pdf) |
| [HRP-25] | [PIB, *Update on PMSMA*, 2 Aug 2024 (25 HRP categories, Annexure-2)](https://pib.gov.in/PressReleasePage.aspx?PRID=2040949) |
| [e-PMSMA] | [MoHFW, *Guidance Note: Extended PMSMA for tracking HRPs*](https://www.nhm.gov.in/New_Update-2022-23/MH/GUIDELINES-%20MH/Guidance_Note-Extended_PMSMA_for_tracking_HRPs.pdf); state rollout: [NHM Himachal circular](https://nhm.hp.gov.in/storage/app/media/uploaded-files/extended%20PMSMA.pdf); status: [PIB, 31 Jul 2026](https://pib.gov.in/PressReleasePage.aspx?PRID=2292344) |
| [MCP] | [MoHFW–MoWCD, *Mother and Child Protection Card* (2018)](https://nhm.gov.in/New-Update-2022-24/CH-Programmes/HBNC-%26-HBYC-Resource-%20Material/Revised-India-MCP-Card-English-%2828-05-2018%29.pdf) |
| [MCP-GB] | [MoHFW, *Guidebook for the MCP Card* (2018)](https://www.nhm.gov.in/New_Updates_2018/NHM_Components/Immunization/Guildelines_for_immunization/MCP_Guide_Book.pdf) |
| [Td-OG] | [MoHFW, *Td Vaccine Operational Guidelines*](https://nhm.gov.in/New_Updates_2018/NHM_Components/Immunization/Guildelines_for_immunization/Td_vaccine_operational_guidelines.pdf) |
| [RCH-ANM] | [MoHFW, *Instruction Manual for ANM to Record Information in RCH Register* v1.1 (UP NHM copy)](https://nhm.up.gov.in/assets/site-files/downloads/Instruction_manual_for_ANM_to_record_information_in_RCH_register_version_1.1.pdf) |
| [HMIS-SC] | [HMIS monthly format, HWC-Sub Centre (updated 18-08-2023; NHM Mizoram copy)](https://nhmmizoram.org/upload/HWC-SC%20Format.pdf) |
| [CHO-MH] | [MoHFW, *Maternal Health Guidance Booklet for CHOs* (Feb 2022)](https://nhm.gov.in/New_Update-2022-23/MH/GUIDELINES-%20MH/CHO_Booklet_%20Maternal_Health-English.pdf) |
| [ASHA-6] | [NHM, *ASHA Module 6*](https://nhm.gov.in/images/pdf/communitisation/asha/book-no-6.pdf) |
| [CMAM] | [MoWCD + MoHFW, *Protocol for Management of Malnutrition in Children* (launched 10 Oct 2023)](https://wcd.gov.in/documents/uploaded/CMAM-Book-10-10-2023%20(1).pdf) |
| [Saksham] | [MoWCD, *Mission Saksham Anganwadi and Poshan 2.0 Scheme Guidelines*](https://wcd.gov.in/documents/uploaded/Mission%20Saksham%20Anganwadi%20and%20Poshan%202.0%20scheme%20guidelines.pdf) |
| [NITI-CMAM] | [NITI Aayog, *Child Nutrition: CMAM report* (2023)](https://www.niti.gov.in/sites/default/files/2023-12/CMAM-report-NITI-Aayog.pdf) |
| [ICMR-SAM] | [ICMR Standard Treatment Workflow: Severe Acute Malnutrition (2019)](https://www.icmr.gov.in/icmrobject/uploads/STWs/1725952337_paediatrics_severe_acute_malnutrition.pdf) |
| [WHO-SAM] | [WHO, *Guideline: Updates on the Management of SAM in Infants and Children* (2013)](https://www.who.int/publications/i/item/9789241506328) |
| [WHO-WFA] | WHO Child Growth Standards, simplified field tables, weight-for-age 0–5 y: [boys](https://cdn.who.int/media/docs/default-source/child-growth/child-growth-standards/indicators/weight-for-age/sft-wfa-boys-z-0-5.pdf), [girls](https://cdn.who.int/media/docs/default-source/child-growth/child-growth-standards/indicators/weight-for-age/sft-wfa-girls-z-0-5.pdf) |
| [PT-2024] | [MoWCD letter: *Updates in Poshan Tracker*, 19 Jun 2024](https://wcd.gov.in/documents/uploaded/Letter_Updation_and_developments_in_Poshan_Tracker_19-06-2024.pdf) |
| [PT-flow] | [Poshan Tracker Process Flow v2.0 (NeGD training deck, third-party mirror)](https://indiaschemes.com/wp-content/uploads/2021/12/Poshan-Tracker-2.0.pdf) |
| [PT-QA] | [Digital India Corp., *Ask Our Experts: Poshan Tracker Q&A* (May 2025)](https://cdn.digitalindiacorporation.in/wp-content/uploads/2025/05/Ask-Our-Experts_-QA-POSHAN-TRACKER-1.pdf) |

---

## 1. ANC home visit: field table

Use these 12 keys. Other register columns, such as LMP, EDD, age, height, parity, blood group and HIV/syphilis status, are captured once at registration. They are not part of the per-visit voice row. The risk engine still needs them (see [2.3](#23-profile-based-hrp-rules)).

"Required" means the column exists in the ANM's RCH register ANC section ([RCH-ANM], PW-2 format) or on the MCP card ANC table ([MCP]).

| key | Hindi label | English label | type | unit | valid range | required? | what workers say (Devanagari / Roman Hinglish) |
|---|---|---|---|---|---|---|---|
| `woman_name` | लाभार्थी का नाम | Beneficiary name | string | — | 2–60 chars | Yes (match to registered PW) | नाम, सुनीता, सुनीता देवी, रमेश की पत्नी, रमेश की बहू / naam, Sunita, Sunita Devi, Ramesh ki wife, Ramesh ki bahu |
| `pregnancy_month` (alt. `gestation_weeks`) | गर्भावस्था का महीना / सप्ताह | Month or weeks of pregnancy | int | months, or completed weeks | months 1–10; weeks 4–42 | Yes. The register stores **completed weeks** ([RCH-ANM] col. 28). Workers say **months**. | 7 महीने, सातवां महीना, सात महीने की है, 32 हफ्ते, 32 सप्ताह / 7 mahine, saatvan mahina, saat mahine ki hai, 7 month, 32 week, 32 hafte |
| `bp_systolic` | रक्तचाप (ऊपर वाला) | BP systolic | int | mmHg | 70–220 | Yes ([RCH-ANM] col. 32; [MCP]) | बीपी 120/80, 120 बटा 80, 120 पर 80, 120 बाय 80, ऊपर 120 नीचे 80, ब्लड प्रेशर, रक्तचाप / BP 120 by 80, one twenty over eighty, upar 120 neeche 80, pressure 120-80 |
| `bp_diastolic` | रक्तचाप (नीचे वाला) | BP diastolic | int | mmHg | 40–140 | Yes | The second number of the BP pair, or "नीचे 80" / "neeche 80" |
| `weight_kg` | वजन | Weight | decimal (0.1) | kg | 30–120 | Yes, every visit ([RCH-ANM] col. 31) | वजन, वज़न, 58 किलो, अट्ठावन, साढ़े 52 / wajan, vajan, weight, 58 kilo, 58 kg, atthavan |
| `hb_g_dl` | हीमोग्लोबिन (खून) | Haemoglobin | decimal (0.1) | g/dL (registers write "gm%") | 3.0–18.0 | Yes, every visit ([RCH-ANM] col. 33) | हीमोग्लोबिन, एचबी, खून 9, खून की मात्रा, साढ़े नौ, 9 ग्राम, खून की कमी है (no number, so ask for one) / Hb, HB, hemoglobin, khoon 9, 9 point 5, khoon ki kami |
| `td_dose` | टीडी टीका (टिटनेस-डिप्थीरिया) | Td dose given today | enum `Td1` \| `Td2` \| `TdB` | — | one value | Yes (the register stores the dose date) | टीटी 2 लग गया, टीडी, पहला टीका, दूसरा टीका, बूस्टर, टिटनेस का इंजेक्शन / TT 2, TT two, Td one, pehla tika, doosra injection, booster. Map TT1/TT2/TT booster to Td1/Td2/TdB ([Td-OG]). |
| `ifa_tablets_given` | आयरन फोलिक एसिड की गोलियां | IFA tablets given (count) | int | tablets | 0–200 | Yes ([RCH-ANM] col. 38) | आयरन की 30 गोली, आयरन फोलिक, लाल गोली, खून की गोली / iron ki goli 30, IFA 30, laal goli, khoon ki goli |
| `calcium_tablets_given` | कैल्शियम की गोलियां | Calcium tablets given (count) | int | tablets | 0–360 | Yes ([MCP]; HMIS counts 360-tablet completion) | कैल्शियम की 60 गोली, सफेद गोली / calcium 60, calcium ki goli, safed goli |
| `urine_albumin` | पेशाब में एल्बुमिन | Urine albumin | enum `nil` \| `trace` \| `1+` \| `2+` \| `3+` (the register stores only P/A) | — | — | Yes if tested ([RCH-ANM] col. 34: Done/Not done, P/A) | पेशाब में एल्बुमिन नहीं, पेशाब साफ है, एल्बुमिन प्लस 2, प्रोटीन आया / urine albumin nil, albumin plus two, peshab mein protein |
| `danger_signs` | खतरे के लक्षण | Danger signs present | enum[] (see vocabulary below) | — | list | Recommended. RCH register col. 40 is "any symptom of high risk pregnancy". | See the next table |
| `next_visit_date` | अगली जांच की तारीख | Next visit date | ISO date | — | after the visit date, within 60 days | Recommended (feeds the due list) | अगली विज़िट 15 तारीख, अगली जांच 9 को, अगले महीने, परसों / agli visit 15 tareekh, next month 9th, parson, agle hafte |

### Danger-sign vocabulary (ANC)

The MCP card lists 6 danger-sign groups ([MCP-GB] p. 6). The RCH register lists high-risk symptoms ([RCH-ANM] col. 40). Both are merged here.

| enum value | Devanagari phrases | Roman phrases |
|---|---|---|
| `bleeding` | खून आना, खून जाना, ब्लीडिंग, खून गिरना | khoon aa raha, bleeding ho rahi, khoon gir raha |
| `severe_headache_blurred_vision` | तेज़ सिरदर्द, सिर में बहुत दर्द, धुंधला दिखना, आंखों के आगे अंधेरा | sar mein tez dard, dhundhla dikh raha, aankhon ke aage andhera |
| `convulsions` | दौरा, झटके, बेहोश हो गई | daura, jhatke, fits, behosh |
| `swelling_face_hands` | चेहरे पर सूजन, हाथ पैर में सूजन, पूरे शरीर में सूजन, अंगूठी टाइट | chehre pe sujan, haath pair mein sujan, poore shareer mein sujan |
| `high_fever` | तेज़ बुखार | tez bukhar, bahut bukhar |
| `reduced_fetal_movement` | बच्चा कम हिल रहा है, हलचल कम है, हलचल बंद | bachcha kam hil raha, harkat kam hai, movement nahi |
| `leaking_fluid` | पानी जा रहा है, पानी की थैली फट गई | paani gir raha, thaili phat gayi |
| `preterm_labour_pain` | समय से पहले दर्द, 8 महीने में दर्द शुरू | time se pehle dard, dard shuru ho gaya |
| `foul_discharge` | बदबूदार पानी, बदबूदार स्राव | badbudaar paani, smell wala discharge |
| `severe_abdominal_pain` | पेट में तेज़ दर्द | pet mein tez dard |
| `breathlessness` | सांस फूलना, सांस लेने में तकलीफ | saans phool rahi, saans lene mein dikkat |

---

## 2. ANC risk rules

### 2.1 Per-visit rules (computable from the 12 fields)

| rule id | condition (exact) | classification / action | source |
|---|---|---|---|
| `hypertension` | `bp_systolic >= 140` **or** `bp_diastolic >= 90` | Hypertension (PIH if after 20 weeks). Re-measure after 4 hours, or after 1 hour if urgent. Refer to PHC-MO. HRP category "Pregnancy Induced Hypertension". | [CHO-ANC] pp. 43–44; [PMSMA-HRC] ("BP >=140/90 in two consecutive readings"); [RCH-ANM] col. 40 ("systolic ≥ 140 and or diastolic ≥ 90"); [HRP-25] |
| `pre_eclampsia` | hypertension **and** `urine_albumin` ≥ `2+` | Pre-eclampsia. Refer to PHC-MO immediately. | [CHO-ANC] p. 20 and p. 30 (diastolic ≥90 on two readings with 2+ proteinuria); [RCH-ANM] col. 34 |
| `severe_pre_eclampsia` | `bp_diastolic >= 110` **and** `urine_albumin` ≥ `3+` | Severe pre-eclampsia. Give inj. MgSO₄ 5 g deep IM in each buttock. Refer urgently to FRU. Diastolic > 110 alone is a "danger sign pointing to imminent eclampsia": test urine at once. | [CHO-ANC] p. 20, p. 30 |
| `anaemia_mild` | `10.0 <= hb_g_dl <= 10.9` | Mild anaemia. Give 2 IFA tablets daily. Follow up every 2 months. | [CHO-ANC] p. 34; [PMSMA-HRC] (mild 10–10.9) |
| `anaemia_moderate` | `7.0 <= hb_g_dl <= 9.9` | Moderate anaemia. Give 2 IFA tablets daily. Re-test Hb monthly. If Hb rises less than 1 g/dL in 2 months, refer to FRU/DH. | [CHO-ANC] p. 35; [PMSMA-HRC] |
| `anaemia_severe` | `hb_g_dl < 7.0` | Severe anaemia. **HRP.** Refer to MO at FRU. Advise hospital delivery. | [CHO-ANC] pp. 27, 29, 36; [PMSMA-HRC] ("Hb less than 7gm/dl"); [RCH-ANM] col. 40; [HRP-25] |
| `anaemia_very_severe` | `hb_g_dl < 5.0` | Hospitalise immediately, whatever the gestation, until Hb > 8 g/dL or delivery. | [CHO-ANC] p. 35 |
| `no_anaemia` | `hb_g_dl >= 11.0` | Normal. Give prophylactic IFA. | [CHO-ANC] p. 21; [PMSMA-HRC] ("anaemia is Hb < 11g/dl") |
| `danger_sign` | `danger_signs` not empty | Take her to the nearest appropriate hospital **immediately** ([MCP]). Bleeding after 20 weeks, reduced movement, fits, generalised swelling, blurred vision and leaking > 12 h all go to the **FRU**. | [MCP-GB] p. 6; [MCP]; FRU list from the [MoHFW *My Safe Motherhood* booklet](https://nhm.gov.in/images/pdf/programmes/maternal-health/guidelines/my_safe_motherhood_booklet_english.pdf) |
| `weight_gain_low` | gain < 1 kg/month from the 2nd trimester (needs the previous visit's weight) | At nutritional risk (IUGR / low birth weight). Counsel. Give supplementary nutrition. | [CHO-ANC] p. 21 (table 2); [MCP] ("gain at least 1 kg every month during the last 6 months") |
| `weight_gain_high` | gain > 3 kg/month | Suspect pre-eclampsia, twins or diabetes. Check BP and urine. | [CHO-ANC] p. 20 |
| `td_due` | No `Td1` on record, **or** `Td1` given ≥ 4 weeks ago and no `Td2`. Skip if `TdB` is on record. | Give the dose due. Td1 goes at the first ANC contact ("early in pregnancy"). Td2 goes 4 weeks after Td1. TdB alone is enough if she got 2 Td/TT doses in a pregnancy within the last 3 years. If Td1 falls after 38 weeks, Td2 can be given postnatally. | [Td-OG] p. 1; [CHO-ANC] p. 32 |
| `ifa_course` | track the total of `ifa_tablets_given` | Prophylaxis: 1 tablet daily (60 mg elemental iron + 500 mcg folic acid) from the 2nd trimester, **180 tablets** in pregnancy, plus 180 postpartum. In the 1st trimester give folic acid 400–500 mcg daily. | [CHO-ANC] p. 21; [MCP-GB]; HMIS item 1.2.4 [HMIS-SC] |
| `calcium_course` | track the total of `calcium_tablets_given` | 500 mg elemental calcium + 250 IU vitamin D3, **1 tablet twice daily** (1 g/day) from **14 weeks**, so **360 tablets** in pregnancy, plus 360 postpartum. Keep a gap of at least 2 hours from IFA. Do not take it on an empty stomach. | [CHO-ANC] pp. 22, 37; HMIS item 1.2.5 [HMIS-SC] |
| `albendazole` | none recorded after 12 weeks | Give 400 mg once after the 1st trimester. | [CHO-ANC] p. 22 |

Other per-visit referral signs in [CHO-ANC] p. 27 (not voice fields, but cheap to add): pulse > 90 or < 60/min; respiratory rate > 30/min with anaemia; fundal height differs from gestational age by more than 3 cm; no fetal movement or heart sound; fetal heart rate outside 120–160/min (p. 26) ("abnormal fetal heart rate" is HRP category 14 in [HRP-25]).

### 2.2 ANC schedule

| visit | timing | source |
|---|---|---|
| ANC 1 (registration) | ≤ 12 weeks, as soon as pregnancy is suspected | [CHO-ANC] p. 15; [RCH-ANM] |
| ANC 2 | 14–26 weeks | same |
| ANC 3 | 28–34 weeks (RCH register, ASHA module). The CHO manual says 28–36. | [RCH-ANM]; [ASHA-6]; [CHO-ANC] |
| ANC 4 | 36 weeks to term | same |
| PMSMA | at least one doctor visit in the 2nd or 3rd trimester, on the **9th of every month**. Recorded as the "5th visit" on the MCP card. | [PMSMA-OG]; [MCP-GB] p. 5 |
| HRP extra visits | **3 additional** ANC visits by an MO or obstetrician after HRP identification. A red sticker goes on the MCP card. Name-based tracking continues until 45 days after delivery. Some districts add a second PMSMA day on the 27th. | [e-PMSMA]; [CHO-MH] §4.1.1.1 |

Keep at least 4 weeks between two ANC check-ups ([RCH-ANM] note 5).

### 2.3 Profile-based HRP rules

These need registration data, not visit data. MoHFW expanded the HRP list from 10 to **25 categories** in 2024 ([HRP-25]). The categories are: HIV, syphilis, severe anaemia, PIH, GDM, hypothyroidism, TB, malaria, previous LSCS, CPD, bad obstetric history, twins/multiple, hepatitis B, abnormal FHR, teenage pregnancy, high fever, RTI/STI, history of stillbirth, congenital malformation, negative blood group, early primi, elderly primi, grand multipara, short stature, and others.

Numeric cut-offs for the profile categories:

| rule | threshold | source |
|---|---|---|
| Young / early primi | age < 20 years (the older ASHA module says < 19) | [PMSMA-HRC]; [ASHA-6] |
| Elderly gravida | age > 35 years | [PMSMA-HRC] |
| Short stature | height < 145 cm ("considered to be at an obstetric risk") | [MCP-GB] p. 5; [CHO-ANC] p. 21 |
| Nutritional risk | height 145–149.9 cm, or BMI < 18.5 (if < 20 weeks), or age 18–< 20 | [CHO-ANC] p. 21 |
| Severe nutritional risk | height < 145 cm, BMI < 16, age < 18, or Hb < 7 | [CHO-ANC] p. 21 |
| Grand multipara | already has 3 or more children (ASHA module wording) | [ASHA-6] |

---

## 3. Child growth-monitoring visit: field table

Use these 12 keys. Poshan Tracker's growth-monitoring screen asks only for **current height and weight** ([PT-flow]). Classification is computed from those inputs, age and sex ([CMAM] step 1). MUAC can be entered ([PT-QA]), but it is not the official screening criterion (see [Section 6](#6-conflicts-and-surprises)).

| key | Hindi label | English label | type | unit | valid range | required? | what workers say (Devanagari / Roman Hinglish) |
|---|---|---|---|---|---|---|---|
| `child_name` | बच्चे का नाम | Child's name | string | — | 1–60 chars | Yes (match to registered child) | आरव, मुन्नी, गोलू, पिंटू (nicknames are common) / Aarav, Munni, Golu |
| `mother_name` | मां का नाम | Mother's name | string | — | 2–60 chars | Yes (Poshan Tracker links a child to the mother) | सुनीता की बेटी, रेखा का बेटा, सुनीता का बच्चा / Sunita ki beti, Rekha ka beta |
| `sex` | लिंग | Sex | enum `M` \| `F` | — | — | Yes. Z-scores are sex-specific. **Do not infer sex from the name.** | लड़का, बेटा, लल्ला / लड़की, बेटी, बिटिया, बच्ची / ladka, beta, boy / ladki, beti, bitiya, girl |
| `age_months` (alt. `dob`) | उम्र (महीने) / जन्म तिथि | Age in completed months, or date of birth | int / ISO date | months | 0–72 | Yes. The register holds DOB. A spoken age is a cross-check. | 14 महीने का, डेढ़ साल (18), ढाई साल (30), सवा साल (15), 2 साल 3 महीने, जन्म 10 जनवरी 2025 / 14 mahine, dedh saal, dhai saal, sawa saal, 2 saal 3 mahine |
| `weight_kg` | वजन | Weight | decimal (0.1; some scales give 0.05) | kg | 1.0–30.0 | Yes, monthly ([Saksham]; [CMAM]) | वजन, 9 किलो 400 ग्राम, 9.4, नौ पॉइंट चार, साढ़े 9 / wajan, 9 kilo 400 gram, 9 point 4, saadhe nau |
| `height_cm` | लंबाई / ऊंचाई | Length (under 2 years, lying) / height (2 years and over, standing) | decimal (0.1) | cm | 45.0–130.0 | Yes, monthly for 6 mo–6 y ([Saksham]) | लंबाई, ऊंचाई, कद, 76 सेंटीमीटर, 76 सेमी / lambai, unchai, height, 76 cm, 76 centimetre |
| `muac_cm` | बांह का घेरा (MUAC) | Mid-upper arm circumference | decimal (0.1) | cm | 7.0–20.0 | Optional. Valid for 6–59 months. | बांह का घेरा 11.2, बाजू की नाप, एमयूएसी, लाल पट्टी, पीली पट्टी, हरी पट्टी / MUAC, baanh ka ghera, laal patti, peeli patti, hari patti |
| `bilateral_oedema` | दोनों पैरों में सूजन | Bilateral pitting oedema | bool | — | — | Yes for SAM classification ([CMAM]: thumb pressure on both feet for 3 seconds leaves a pit) | दोनों पैरों में सूजन, दबाने पर गड्ढा, सूजन नहीं है / dono pairon mein sujan, dabane pe gaddha, sujan nahi |
| `illness_signs` | बीमारी के लक्षण | Illness / referral signs | enum[] `diarrhoea`, `fever`, `fast_breathing`, `vomiting`, `not_feeding`, `lethargic`, `convulsions` | — | list | Recommended ([CMAM] step 8 transfer criteria) | दस्त, बुखार, खांसी, सांस तेज़, उल्टी, खाना नहीं खा रहा, सुस्त, दौरे / dast, loose motion, bukhar, khansi, saans tez, ulti, khana nahi kha raha, sust |
| `feeding` | आहार (स्तनपान / ऊपरी आहार) | Feeding status | enum `exclusive_bf` \| `bf_plus_complementary` \| `no_bf` | — | — | Optional (Poshan Tracker "Enter information" form) | सिर्फ मां का दूध, ऊपर का खाना शुरू, दाल का पानी, खिचड़ी / sirf maa ka doodh, upar ka khana, khichdi |
| `vaccines_given` | आज लगे टीके / खुराक | Vaccines or supplements given today | string[] (UIP codes, e.g. `MR1`, `Penta3`, `VitA1`) | — | — | Optional (MCP card, ANM's RCH register) | खसरे का टीका, एमआर, पेंटा 3, विटामिन ए की खुराक, पोलियो की दवा / MR ka tika, penta teen, Vitamin A, polio drops |
| `next_visit_date` | अगली विज़िट | Next visit / weighing date | ISO date | — | after the visit date | Optional | अगली बार 28 तारीख, अगले महीने / agli baar 28 tarikh, agle mahine |

Measurement rule (WHO convention): measure length lying down below 2 years and height standing from 2 years. The MCP card plots weight-for-age, and length/height-for-age up to 3 years ([MCP]).

---

## 4. Child risk rules

All z-scores use the WHO Child Growth Standards (0–60 months). Poshan Tracker computes them automatically ([CMAM] step 1). Appendix A has the weight-for-age cut-offs, so the prototype can flag underweight with no library. Weight-for-height needs the WHO WFL/WFH tables ([WHO tables](https://www.who.int/tools/child-growth-standards/standards/weight-for-length-height)).

| rule id | condition (exact) | classification / action | source |
|---|---|---|---|
| `underweight_moderate` (MUW) | `-3 <= WAZ < -2` | Moderately underweight. Enrol in the Supplementary Nutrition Programme at the AWC. Home visit fortnightly. | [CMAM]; [WHO-WFA] |
| `underweight_severe` (SUW) | `WAZ < -3` | Severely underweight. Manage at the AWC if there is no medical complication. Visit weekly for the 1st month, then fortnightly. Screen at the PHC within 3–5 days. **Under 6 months: refer directly to NRC.** | [CMAM] steps 3–4, 8 |
| `wasting_moderate` (MAM) | `-3 <= WHZ < -2` | MAM. Manage at the AWC. | [CMAM]; [NITI-CMAM] |
| `wasting_severe` (SAM) | `WHZ < -3`, **or** `bilateral_oedema = true`, or visible severe wasting | SAM. Do an **appetite test** at the AWC. If she fails it or has medical complications, refer to **NRC**. If she passes, enrol in SNP and send for PHC-MO assessment within 3–5 days. Share the SAM list with ASHA and ANM within 2 days. | [CMAM] steps 1–5, Annex V |
| `sam_muac` | 6–59 months **and** `muac_cm < 11.5` | SAM by MUAC (WHO/MoHFW). Use it as a confirmatory or extra flag (see conflict note C1). | [WHO-SAM]; [ICMR-SAM]; [NITI-CMAM] |
| `mam_muac` | 6–59 months **and** `11.5 <= muac_cm < 12.5` | MAM by MUAC. The ICMR STW writes this as 11.5–12.4 cm. | [NITI-CMAM]; [ICMR-SAM] |
| `infant_u6_sam` | `age_months < 6` **and** (visible wasting, oedema, too weak to suckle, or `WAZ < -3`) | Refer immediately to a health facility or NRC. The ICMR STW also uses MUAC < 11.0 cm for 0–6 months. | [CMAM] step 3; [ICMR-SAM] |
| `stunting` | `HAZ < -2` (severe if `< -3`) | Stunted (chronic malnutrition). Counsel. | [CMAM] intro; WHO |
| `transfer_to_phc` | any of: fever > 39 °C, hypothermia < 35 °C, severe pneumonia, diarrhoea > 5 watery stools in 12 h or dehydration, severe anaemia, not alert or convulsions, new oedema, not eating for 3 days, weight loss for 2 consecutive weeks, no weight gain for 2 consecutive weeks, not recovered after 3 months | Transfer the MAM/MUW/SUW/SAM child to PHC/CHC. | [CMAM] step 8 |
| `growth_faltering` | weight this month ≤ last month's weight (flat or falling curve) | Counsel and track. Refer to MO if it persists. Heuristic: [CMAM] names "growth faltering" as a referral trigger but gives no number. | [CMAM] step 8; [MCP] growth chart bands |
| `measure_due` | no weight/height this calendar month | Measure height and weight every month for 6 months–6 years. A child missed this month must be measured next month. | [Saksham] §vii |
| `discharge` (for follow-up) | `WHZ >= -2` **or** `muac_cm >= 12.5`, with no oedema for 2 weeks | SAM recovered. Monitor MAM/MUW until 2 months after reaching normal. Monitor SAM/SUW until 6 years of age. | [WHO-SAM]; [CMAM] step 9 |

MUAC tape colours: red < 11.5 cm, yellow 11.5–12.4 cm, green ≥ 12.5 cm. These follow the cut-offs above. Workers often say only the colour ("लाल पट्टी में" / "laal patti mein").

The MCP card's weight-for-age chart labels three bands: "Good/Normal", "Moderately underweight (below −2 SD to −3 SD): Dangerous", and "Severely underweight (below −3 SD): Very dangerous. Talk to AWW/ANM immediately" ([MCP]).

Over 60 months: the WHO 0–5 standards stop at 60 months. Poshan Tracker covers 0–6 years. For 61–72 months, use the [WHO 2007 reference, weight-for-age 5–10 y](https://www.who.int/tools/growth-reference-data-for-5to19-years).

---

## 5. Spoken utterances with expected extraction (25)

### Conventions

- **Visit date = 2026-11-28.** "15 तारीख" resolves to the next 15th strictly after the visit date, so 2026-12-15.
- Only fields that were spoken appear in the JSON. A missing field is **absent**, not null. `missing_required` lists the register fields the app should ask for next.
- Self-corrections ("58 नहीं 56", "nahi nahi", "sorry", "matlab", "galat bola"): **the last value wins**.
- `flags` are the expected risk-rule ids from Sections 2 and 4. They are computed outputs, not spoken fields.
- Devanagari lines are written the way Chrome `hi-IN` most likely outputs them: Western digits for multi-digit numbers, English loanwords in Devanagari, no punctuation. Some lines deliberately keep numbers as Hindi words, to test the word-to-number path. See [5.3](#53-what-chrome-hi-in-outputs-for-numbers).

### 5.1 ANC (13)

**A1** (Devanagari, the canonical example)
> सुनीता 7 महीने बीपी 120/80 वजन 58 टीटी 2 लग गया
```json
{"woman_name":"सुनीता","pregnancy_month":7,"bp_systolic":120,"bp_diastolic":80,"weight_kg":58,"td_dose":"Td2",
 "flags":[],"missing_required":["hb_g_dl","ifa_tablets_given","calcium_tablets_given"]}
```

**A2** (Roman, BP said with "by")
> Rekha Devi chhatha mahina BP 140 by 95 Hb 9.5 wajan 61 kilo
```json
{"woman_name":"Rekha Devi","pregnancy_month":6,"bp_systolic":140,"bp_diastolic":95,"hb_g_dl":9.5,"weight_kg":61,
 "flags":["hypertension","anaemia_moderate"],"missing_required":["urine_albumin"]}
```

**A3** (Devanagari, self-correction)
> पूजा का वजन 58 नहीं 56 किलो बीपी 110/70 खून 10.5
```json
{"woman_name":"पूजा","weight_kg":56,"bp_systolic":110,"bp_diastolic":70,"hb_g_dl":10.5,
 "flags":["anaemia_mild"],"missing_required":["pregnancy_month"]}
```

**A4** (Devanagari, numbers as Hindi words, no units)
> गीता आठवां महीना वजन अट्ठावन हीमोग्लोबिन साढ़े आठ
```json
{"woman_name":"गीता","pregnancy_month":8,"weight_kg":58,"hb_g_dl":8.5,
 "flags":["anaemia_moderate"],"missing_required":["bp_systolic","bp_diastolic"]}
```

**A5** (Roman, fields out of order, date)
> Hb 6.8 hai naam Kavita 30 iron ki goli di agli visit 15 tareekh
```json
{"hb_g_dl":6.8,"woman_name":"Kavita","ifa_tablets_given":30,"next_visit_date":"2026-12-15",
 "flags":["anaemia_severe","HRP"],"missing_required":["pregnancy_month","bp_systolic","bp_diastolic","weight_kg"]}
```

**A6** (Devanagari, danger signs with severe BP)
> सरिता नौ महीने की है बीपी 150/110 सिर में तेज़ दर्द और धुंधला दिख रहा है चेहरे और हाथों पर सूजन
```json
{"woman_name":"सरिता","pregnancy_month":9,"bp_systolic":150,"bp_diastolic":110,
 "danger_signs":["severe_headache_blurred_vision","swelling_face_hands"],
 "flags":["hypertension","diastolic_ge_110_imminent_eclampsia","danger_sign","refer_FRU_now"],
 "missing_required":["urine_albumin"]}
```

**A7** (Roman, most fields missing)
> Anita ka pehla tika lag gaya Td one 4 mahine
```json
{"woman_name":"Anita","td_dose":"Td1","pregnancy_month":4,
 "flags":["td2_due_in_4_weeks"],"missing_required":["bp_systolic","bp_diastolic","weight_kg","hb_g_dl"]}
```

**A8** (Devanagari, weeks instead of months, "बटा", no units)
> मीना 32 हफ्ते बीपी 130 बटा 85 वजन 64 पेशाब में एल्बुमिन नहीं
```json
{"woman_name":"मीना","gestation_weeks":32,"bp_systolic":130,"bp_diastolic":85,"weight_kg":64,"urine_albumin":"nil",
 "flags":[],"missing_required":["hb_g_dl"]}
```

**A9** (Roman, BP in English number words, name at the end)
> BP one forty over ninety weight fifty five calcium 60 goli di Sushila saatva mahina
```json
{"bp_systolic":140,"bp_diastolic":90,"weight_kg":55,"calcium_tablets_given":60,"woman_name":"Sushila","pregnancy_month":7,
 "flags":["hypertension"],"missing_required":["hb_g_dl","urine_albumin"]}
```
140/90 is exactly at the cut-off. The rule is `>=`, so it flags.

**A10** (Devanagari, Td booster and reduced fetal movement)
> लक्ष्मी को बूस्टर लगा बच्चा कम हिल रहा है बोल रही है आठ महीने
```json
{"woman_name":"लक्ष्मी","td_dose":"TdB","danger_signs":["reduced_fetal_movement"],"pregnancy_month":8,
 "flags":["danger_sign","refer_FRU_now"],"missing_required":["bp_systolic","bp_diastolic","weight_kg","hb_g_dl"]}
```

**A11** (Roman, "upar/neeche" BP with a mid-sentence correction)
> Shabnam BP upar 120 neeche 90 sorry neeche 80 Hb 11.2 wajan 52.5
```json
{"woman_name":"Shabnam","bp_systolic":120,"bp_diastolic":80,"hb_g_dl":11.2,"weight_kg":52.5,
 "flags":[],"missing_required":["pregnancy_month"]}
```

**A12** (Devanagari, two tablet counts, PMSMA date)
> रानी पांच महीने वजन 49 आयरन की 30 गोली और कैल्शियम की 60 गोली दी अगली जांच 9 तारीख को पीएमएसएमए में
```json
{"woman_name":"रानी","pregnancy_month":5,"weight_kg":49,"ifa_tablets_given":30,"calcium_tablets_given":60,
 "next_visit_date":"2026-12-09","flags":[],"missing_required":["bp_systolic","bp_diastolic","hb_g_dl"]}
```

**A13** (Roman, bleeding, Hb with "point")
> Pinky ko bleeding ho rahi hai teesra mahina khoon saat point paanch
```json
{"woman_name":"Pinky","danger_signs":["bleeding"],"pregnancy_month":3,"hb_g_dl":7.5,
 "flags":["danger_sign","refer_now","anaemia_moderate"],"missing_required":["bp_systolic","bp_diastolic","weight_kg"]}
```

### 5.2 Child growth (12)

WHO weight-for-age cut-offs used below come from Appendix A.

**C1** (Devanagari, complete row)
> आरव लड़का 14 महीने वजन 9.4 किलो लंबाई 76 सेंटीमीटर
```json
{"child_name":"आरव","sex":"M","age_months":14,"weight_kg":9.4,"height_cm":76,"flags":[]}
```
Boys at 14 months: −2 SD = 8.1 kg, so 9.4 kg is normal.

**C2** (Roman, child identified only through the mother)
> Sunita ki beti 2 saal ki wajan 8.5 kilo height 80 cm
```json
{"mother_name":"Sunita","sex":"F","age_months":24,"weight_kg":8.5,"height_cm":80,"flags":["underweight_moderate"],
 "missing_required":["child_name","bilateral_oedema"]}
```
Girls at 24 months: −3 SD = 8.1 kg and −2 SD = 9.0 kg, so 8.5 kg is moderately underweight.

**C3** (Devanagari, MUAC red and oedema: SAM)
> रिया लड़की डेढ़ साल वजन 7 किलो बांह का घेरा 11.2 दोनों पैरों में सूजन है
```json
{"child_name":"रिया","sex":"F","age_months":18,"weight_kg":7.0,"muac_cm":11.2,"bilateral_oedema":true,
 "flags":["underweight_severe","sam_muac","wasting_severe","refer_NRC"],"missing_required":["height_cm"]}
```
Girls at 18 months: −3 SD = 7.2 kg.

**C4** (Roman, self-correction; sex not stated)
> Rohan ka weight 12.5 nahi nahi 11.5 umar 3 saal height 92
```json
{"child_name":"Rohan","weight_kg":11.5,"age_months":36,"height_cm":92,
 "flags":[],"missing_required":["sex","bilateral_oedema"]}
```
Not underweight for either sex (−2 SD = 11.3 kg for boys, 10.8 kg for girls). Still ask for sex: do not infer it from "Rohan".

**C5** (Devanagari, weight in Hindi words with grams)
> बच्चे का वजन नौ किलो चार सौ ग्राम उम्र ग्यारह महीने लड़का नाम कबीर
```json
{"weight_kg":9.4,"age_months":11,"sex":"M","child_name":"कबीर","flags":[],"missing_required":["height_cm"]}
```

**C6** (Roman, illness signs)
> Priya ladki 9 mahine wajan 6.2 teen din se dast aur bukhar
```json
{"child_name":"Priya","sex":"F","age_months":9,"weight_kg":6.2,"illness_signs":["diarrhoea","fever"],
 "flags":["underweight_moderate","check_dehydration"],"missing_required":["height_cm"]}
```
Girls at 9 months: −3 SD = 5.8 kg and −2 SD = 6.5 kg. "teen din se" means a duration of 3 days. It is not a value for any field.

**C7** (Devanagari, minimal: only weight)
> मुन्नी का वजन 10 किलो
```json
{"child_name":"मुन्नी","weight_kg":10,"flags":[],"missing_required":["sex","age_months","height_cm"]}
```
It cannot be classified without age and sex.

**C8** (Roman, MUAC said as a tape colour and a number)
> Ankit 4 saal ka ladka weight 13 MUAC peeli patti mein 12 cm
```json
{"child_name":"Ankit","age_months":48,"sex":"M","weight_kg":13,"muac_cm":12.0,"flags":["mam_muac"],
 "missing_required":["height_cm"]}
```
Weight is normal (boys at 48 months: −2 SD = 12.7 kg). MUAC 12.0 cm is in the yellow band. If only "peeli patti" were said, store `muac_band:"yellow"` and leave out `muac_cm`.

**C9** (Devanagari, infant under 6 months)
> 4 महीने की बच्ची वजन 4.5 किलो मां का दूध ही पी रही है
```json
{"sex":"F","age_months":4,"weight_kg":4.5,"feeding":"exclusive_bf","flags":["underweight_moderate"],
 "missing_required":["child_name","height_cm"]}
```
Girls at 4 months: −3 SD = 4.4 kg and −2 SD = 5.0 kg.

**C10** (Roman, vaccines and a date that equals today's day of month)
> Aaj Arjun ko MR ka pehla tika aur Vitamin A diya 9 mahine wajan 8 kilo 200 gram agli baar 28 tarikh
```json
{"child_name":"Arjun","vaccines_given":["MR1","VitA1"],"age_months":9,"weight_kg":8.2,"next_visit_date":"2026-12-28",
 "flags":[],"missing_required":["sex","height_cm"]}
```
Today is the 28th, so "28 tarikh" means next month. The weight is normal for both sexes.

**C11** (Devanagari, date of birth instead of age, units mixed, "साढ़े")
> लंबाई 84 सेमी वजन साढ़े 10 ज़ोया लड़की जन्म 10 जनवरी 2025
```json
{"height_cm":84,"weight_kg":10.5,"child_name":"ज़ोया","sex":"F","dob":"2025-01-10","age_months":22,"flags":[]}
```
`age_months` is derived as completed months on 2026-11-28. Girls at 22 months: −2 SD = 8.7 kg.

**C12** (Roman, severely underweight and not eating)
> Golu ladka 2 saal 6 mahine wajan 9 kilo khana nahi kha raha
```json
{"child_name":"Golu","sex":"M","age_months":30,"weight_kg":9.0,"illness_signs":["not_feeding"],
 "flags":["underweight_severe","phc_screen_3_5_days","transfer_to_phc_if_3_days"],"missing_required":["height_cm","bilateral_oedema"]}
```
Boys at 30 months: −3 SD = 9.4 kg.

### 5.3 What Chrome `hi-IN` outputs for numbers

**Not verified empirically.** I tried to feed macOS Hindi TTS audio (voice "Lekha") into Chrome through `--use-file-for-fake-audio-capture`, both headless and headed. The recogniser started but returned `no-speech` every time, because the fake audio device is not routed to Chrome's speech service. A 5-minute manual test with a real microphone is the only reliable check. Suggested test phrases:

1. "बीपी एक सौ बीस बटा अस्सी"
2. "वजन अट्ठावन किलो"
3. "हीमोग्लोबिन साढ़े नौ"
4. "टीटी दो लग गया"
5. "अगली विज़िट पंद्रह तारीख"

What the evidence suggests:

- **Multi-digit numbers most likely come back as Western digits (58, 120).** Google's ASR applies inverse text normalisation, and Google Cloud STT users report numbers coming back as digits with no way to switch it off ([Google forum, 2025](https://discuss.google.dev/t/speech-to-text-unexpected-transcribing-numbers-as-digits/181656)). Other Indian ASR vendors document the same digit default for Hindi when formatting is on ([Gnani ITN docs](https://docs.gnani.ai/api/STT/speech-to-text)). Devanagari numerals (१२०) are possible but uncommon. The Constitution makes 1, 2, 3 the official form, with १, २, ३ allowed ([VoiceSnap notes](https://www.voicesnap.pro/tools/voice-typing/hindi)).
- **Single digits and fraction words often stay as words.** Expect सात, साढ़े नौ, डेढ़ and ढाई. Whisper-based Hindi pipelines return everything as words: "एक सौ दस बटा सत्तर" for 110/70 ([hindi-normalize write-up, from an ASHA voice-form project](https://dev.to/tushar9802/whisper-transcribes-spoken-hindi-numbers-as-words-not-digits-so-i-made-a-library-to-convert-them-3m95)).
- **English loanwords come back inconsistently.** The same word may appear in Devanagari (बीपी, वेट, हीमोग्लोबिन) or in Latin (BP). Google's researchers call this a known Hindi-English ASR issue ([VoiceSnap notes](https://www.voicesnap.pro/tools/voice-typing/hindi)).
- **There is no punctuation.** For a BP pair, expect any of "120/80", "120 बटा 80", "120 बाय 80", "120 पर 80" or "120 80".
- Chrome also supports **on-device** `hi-IN` recognition through `processLocally = true` ([Web Speech API explainer](https://github.com/WebAudio/web-speech-api/blob/main/explainers/on-device-speech-recognition.md)). That could make offline use possible, but its number formatting is also unverified.

**Design implication:** the parser must accept all three forms (digits, Devanagari numerals, Hindi or English number words) and normalise before extraction.

### 5.4 Number-word cheat sheet for the parser

| meaning | Devanagari | Roman |
|---|---|---|
| BP values | सौ 100, एक सौ दस 110, एक सौ बीस 120, एक सौ तीस 130, एक सौ चालीस 140, एक सौ पचास 150; साठ 60, सत्तर 70, अस्सी 80, पचासी 85, नब्बे 90, पंचानबे 95 | sau, ek sau bees, ek sau chalees; saath, sattar, assi, pachasi, nabbe |
| Weights | पैंतालीस 45, पचास 50, बावन 52, पचपन 55, छप्पन 56, सत्तावन 57, अट्ठावन 58, साठ 60, बासठ 62, पैंसठ 65 | paintalis, pachas, baavan, pachpan, chhappan, sattavan, atthavan, baasath, painsath |
| Numbers ending in 9 ("one less than the next ten") | उनतीस 29, उनतालीस 39, उनचास 49, उनसठ 59, उनहत्तर 69, उन्यासी/उनासी 79, नवासी 89, निन्यानवे 99 | untees, untalis, unchaas, unsath, unhattar, unyasi, navasi, ninyanve |
| Fractions | साढ़े X = X.5; सवा X = X.25; पौने X = X − 0.25; डेढ़ = 1.5; ढाई = 2.5; पॉइंट = decimal point | saadhe, sawa, paune, dedh, dhai, point |
| Ordinal months | पहला, दूसरा, तीसरा, चौथा, पांचवां, छठा, सातवां, आठवां, नौवां | pehla, doosra, teesra, chautha, paanchvan, chhatha, saatvan, aathvan, nauvan |
| Compound units | 9 किलो 400 ग्राम = 9.4 kg; 2 साल 6 महीने = 30 months | 9 kilo 400 gram; 2 saal 6 mahine |

Parsing traps:

- "दो तीन दिन" means "2–3 days". It is not 5.
- "कर दो" contains the verb दो, not the number 2.
- "टीटी 2" is a dose number, not a quantity.
- "teen din se" is a duration, not a value.

---

## 6. Conflicts and surprises

- **C1. MoWCD does not endorse MUAC for SAM screening at Anganwadis.** The 2023 CMAM protocol identifies SAM by **WHZ < −3 SD and/or bilateral pitting oedema**, followed by an appetite test ([CMAM]). NITI Aayog states that MoWCD restricts MUAC to emergencies such as COVID or disasters ([NITI-CMAM]). MUAC < 11.5 cm (6–59 months) is the WHO and MoHFW/ICMR criterion ([WHO-SAM], [ICMR-SAM]). So "SAM by MUAC < 11.5" is right clinically, but it is not what Poshan Tracker classifies on. Keep MUAC as an optional extra flag.
- **C2. Thresholds drift between documents.**
  - HMIS counts "Hb < 11 (7.1–10.9)" and "Hb ≤ 7" ([HMIS-SC]). The clinical guidance uses Hb < 7 for severe ([CHO-ANC]).
  - HMIS heads its hypertension item "BP > 140/90" ([HMIS-SC]). The RCH register and the clinical guidance use **≥ 140 and/or ≥ 90** ([RCH-ANM], [PMSMA-HRC]).
  - The older ASHA module calls Hb 7–11 "moderate" ([ASHA-6]). The current scale is mild 10–10.9, moderate 7–9.9, severe < 7 ([CHO-ANC], [PMSMA-HRC]).
  - The RCH register v1.1 still says "100 IFA tablets" and "TT" ([RCH-ANM]). Current guidance says 180 IFA ([CHO-ANC], [HMIS-SC]).
  - Use the clinical numbers in Section 2.
- **C3. ASHAs usually do not measure BP or Hb themselves.** The ANM measures them at VHSND, the sub-centre or PMSMA ([ASHA-6]: "This can be done at the VHND by the ANM"). An ASHA's home visit is counselling, IFA compliance, danger signs, birth preparedness, and reminders and escort ([ASHA-6]). So a voice line like "BP 120/80, wajan 58" comes either from an **ANM/CHO at VHSND** or from an **ASHA reading values off the MCP card**. The app may want a "source" field (measured vs from card).
- **C4. Months vs weeks.** Workers say "7 महीने", but the RCH register wants **completed weeks of pregnancy** ([RCH-ANM] col. 28). Derive weeks from LMP when it is known. Do not multiply months by 4.3 silently: store both and flag the value as approximate.
- **C5. TT is officially Td, but people still say "TT".** All earlier TT doses stay valid. Where a register still has TT columns, Td is recorded in them ([Td-OG]). Map "TT 1/2/booster" to Td1/Td2/TdB.
- **C6. Anganwadi workers also capture ANC data.** Since June 2024, Poshan Tracker makes AWWs fill **height, weight, haemoglobin and ANC date** for pregnant women ([PT-2024], item 13). One voice row could feed both the health (RCH) and nutrition (Poshan Tracker) systems.
- **C7. Poshan Tracker added a "confirm before submit" step** for height and weight, to cut data-entry errors ([PT-2024], item 14). A voice app should keep this: read back the values, then save.
- **C8. Height frequency differs.** Saksham and CMAM say measure height **every month** ([Saksham], [CMAM]). The 2022 CHO booklet still says weigh monthly and measure height **quarterly** ([CHO-MH] p. 10). Follow Saksham.
- **C9. Most of the 25 HRP categories are not visit fields** ([HRP-25]). Only severe anaemia, PIH, high fever and abnormal FHR come out of a visit. The rest (age, height, parity, LSCS, blood group, infections, history) come from the registration profile.

---

## 7. How the visits actually flow, and where the data lands

### 7.1 ANC

**Who does what**

- **ASHA**
  - Spends 2–3 hours a day, 4–5 days a week, on home visits. Gives priority to homes with a pregnant woman ([ASHA-6]).
  - Diagnoses pregnancy with the Nischay kit and gets the woman registered in the 1st trimester.
  - Reminds her of due ANC visits, the Td dose and PMSMA on the 9th, and escorts her if needed.
  - Checks IFA and calcium compliance by counting tablets left and counsels on side effects (black stool is normal).
  - Counsels on diet, rest and the birth-preparedness plan. Asks about danger signs and refers. Makes sure the MCP card is updated ([ASHA-6]).
- **ANM / CHO** at VHSND, the sub-centre (HWC) or PMSMA ([CHO-ANC] §2.2; [CHO-MH] §3.1):
  - Takes history, weight, BP, pallor and oedema. Does the abdominal exam (fundal height, fetal heart rate).
  - Tests Hb with a digital haemoglobinometer, and urine for albumin and sugar.
  - Gives Td, IFA, calcium and albendazole.
  - Identifies and refers HRPs.
- **HRP women** get a red sticker on the MCP card, a Red HRP card kept by the ASHA, and 3 extra MO visits ([e-PMSMA]).

**Records**

| record | kept by | what goes in |
|---|---|---|
| **MCP card** (the woman's copy, joint MoHFW–MoWCD) | the woman | Per-visit date, weeks of pregnancy, weight, pulse, BP, pallor, oedema, jaundice, fundal height, fetal movements, FHR, Hb, urine albumin/sugar, Td dates, tablets given ([MCP]) |
| **RCH register** (ANM). PW-1 = registration (LMP, weight at registration, …). PW-2 = up to 4 ANC visits. | ANM | Date, place, weeks of pregnancy, weight, BP systolic/diastolic, Hb, urine albumin/sugar (P/A), TT/Td dates, folic acid and IFA tablet counts, high-risk symptoms, referral ([RCH-ANM]) |
| **RCH portal** | ANM, via the ANMOL tablet app or a data operator | Name-based data from the RCH register ([CHO-MH] §6) |
| **HMIS** monthly facility report (aggregate counts) | Sub-centre / HWC | Items 1.1–1.8: new registrations by age band, 1st-trimester registration, Td1/Td2/booster, 180 IFA, 360 calcium, albendazole, 4+ ANC, new hypertension cases, Hb tested 4+ times, Hb < 11, Hb ≤ 7, HRP antepartum, referrals ([HMIS-SC]) |
| **PMSMA register / HRP line list** and the e-PMSMA portal | PMSMA facility; the CHO keeps the HRP list for her area | Every HRP, tracked until 45 days postpartum ([e-PMSMA]) |
| **Village Health Register** and **ASHA diary** | ASHA | The pregnancy list and work log. The diary drives performance-based incentives ([ASHA-6]). |
| **Poshan Tracker** | AWW | Pregnant woman's height, weight, Hb and ANC date ([PT-2024]) |

### 7.2 Child growth monitoring

**Who does what**

- **AWW**
  - Weighs and measures every child aged 0–6 years **every month** ([Saksham], [CMAM] Annex V).
    - Weight: digital scale (infant scale for babies).
    - Length: infantometer, child lying down, under 2 years.
    - Height: stadiometer, child standing, 2 years and over.
  - Checks for bilateral pitting oedema (thumb pressure on both feet for 3 seconds).
  - Enters height and weight in **Poshan Tracker**. The app shows the WHO-based status: underweight, stunting, wasting, SAM/MAM ([PT-flow], [CMAM]).
  - Plots weight on the **MCP card** growth chart.
  - Counsels the mother. Children not brought to the AWC are covered by home visits. The AWW dashboard lists home visits and growth monitoring that are due or done, plus SAM and underweight children ([MoWCD dashboard letter](https://wcd.gov.in/documents/uploaded/letter-updation%20and%20developments%20in%20Poshan%20Tracker%20Application%20and%20Dashboard%20enhancements-reg.pdf)).
- **For a SAM child** ([CMAM]):
  - The AWW does an appetite test at the AWC with the caregiver present.
  - If the child fails or has complications, the AWW refers to the NRC.
  - If the child passes, the AWW enrols them in supplementary nutrition. The PHC-MO screens them within 3–5 days.
  - The AWW shares the SAM list with ASHA and ANM within 2 days.
  - Follow-up visits are weekly for the 1st month, then fortnightly.
- **Data lands in:**
  - Poshan Tracker: this replaced most paper AWC registers. Growth history is shown per child for 0–6 years.
  - The MCP card.
  - Immunisation: the ANM's RCH register and RCH portal, then HMIS.
  - NRC records, for children referred there.

---

## Appendix A. WHO weight-for-age cut-offs (kg), 0–60 months

Copied from the WHO simplified field tables ([WHO-WFA]): boys and girls, z-scores, by completed month.

Classify as: weight < −3 SD → `underweight_severe`; −3 SD ≤ weight < −2 SD → `underweight_moderate`.

| Age (months) | Boys -3SD | Boys -2SD | Boys median | Girls -3SD | Girls -2SD | Girls median |
|---|---|---|---|---|---|---|
| 0 | 2.1 | 2.5 | 3.3 | 2.0 | 2.4 | 3.2 |
| 1 | 2.9 | 3.4 | 4.5 | 2.7 | 3.2 | 4.2 |
| 2 | 3.8 | 4.3 | 5.6 | 3.4 | 3.9 | 5.1 |
| 3 | 4.4 | 5.0 | 6.4 | 4.0 | 4.5 | 5.8 |
| 4 | 4.9 | 5.6 | 7.0 | 4.4 | 5.0 | 6.4 |
| 5 | 5.3 | 6.0 | 7.5 | 4.8 | 5.4 | 6.9 |
| 6 | 5.7 | 6.4 | 7.9 | 5.1 | 5.7 | 7.3 |
| 7 | 5.9 | 6.7 | 8.3 | 5.3 | 6.0 | 7.6 |
| 8 | 6.2 | 6.9 | 8.6 | 5.6 | 6.3 | 7.9 |
| 9 | 6.4 | 7.1 | 8.9 | 5.8 | 6.5 | 8.2 |
| 10 | 6.6 | 7.4 | 9.2 | 5.9 | 6.7 | 8.5 |
| 11 | 6.8 | 7.6 | 9.4 | 6.1 | 6.9 | 8.7 |
| 12 | 6.9 | 7.7 | 9.6 | 6.3 | 7.0 | 8.9 |
| 13 | 7.1 | 7.9 | 9.9 | 6.4 | 7.2 | 9.2 |
| 14 | 7.2 | 8.1 | 10.1 | 6.6 | 7.4 | 9.4 |
| 15 | 7.4 | 8.3 | 10.3 | 6.7 | 7.6 | 9.6 |
| 16 | 7.5 | 8.4 | 10.5 | 6.9 | 7.7 | 9.8 |
| 17 | 7.7 | 8.6 | 10.7 | 7.0 | 7.9 | 10.0 |
| 18 | 7.8 | 8.8 | 10.9 | 7.2 | 8.1 | 10.2 |
| 19 | 8.0 | 8.9 | 11.1 | 7.3 | 8.2 | 10.4 |
| 20 | 8.1 | 9.1 | 11.3 | 7.5 | 8.4 | 10.6 |
| 21 | 8.2 | 9.2 | 11.5 | 7.6 | 8.6 | 10.9 |
| 22 | 8.4 | 9.4 | 11.8 | 7.8 | 8.7 | 11.1 |
| 23 | 8.5 | 9.5 | 12.0 | 7.9 | 8.9 | 11.3 |
| 24 | 8.6 | 9.7 | 12.2 | 8.1 | 9.0 | 11.5 |
| 25 | 8.8 | 9.8 | 12.4 | 8.2 | 9.2 | 11.7 |
| 26 | 8.9 | 10.0 | 12.5 | 8.4 | 9.4 | 11.9 |
| 27 | 9.0 | 10.1 | 12.7 | 8.5 | 9.5 | 12.1 |
| 28 | 9.1 | 10.2 | 12.9 | 8.6 | 9.7 | 12.3 |
| 29 | 9.2 | 10.4 | 13.1 | 8.8 | 9.8 | 12.5 |
| 30 | 9.4 | 10.5 | 13.3 | 8.9 | 10.0 | 12.7 |
| 31 | 9.5 | 10.7 | 13.5 | 9.0 | 10.1 | 12.9 |
| 32 | 9.6 | 10.8 | 13.7 | 9.1 | 10.3 | 13.1 |
| 33 | 9.7 | 10.9 | 13.8 | 9.3 | 10.4 | 13.3 |
| 34 | 9.8 | 11.0 | 14.0 | 9.4 | 10.5 | 13.5 |
| 35 | 9.9 | 11.2 | 14.2 | 9.5 | 10.7 | 13.7 |
| 36 | 10.0 | 11.3 | 14.3 | 9.6 | 10.8 | 13.9 |
| 37 | 10.1 | 11.4 | 14.5 | 9.7 | 10.9 | 14.0 |
| 38 | 10.2 | 11.5 | 14.7 | 9.8 | 11.1 | 14.2 |
| 39 | 10.3 | 11.6 | 14.8 | 9.9 | 11.2 | 14.4 |
| 40 | 10.4 | 11.8 | 15.0 | 10.1 | 11.3 | 14.6 |
| 41 | 10.5 | 11.9 | 15.2 | 10.2 | 11.5 | 14.8 |
| 42 | 10.6 | 12.0 | 15.3 | 10.3 | 11.6 | 15.0 |
| 43 | 10.7 | 12.1 | 15.5 | 10.4 | 11.7 | 15.2 |
| 44 | 10.8 | 12.2 | 15.7 | 10.5 | 11.8 | 15.3 |
| 45 | 10.9 | 12.4 | 15.8 | 10.6 | 12.0 | 15.5 |
| 46 | 11.0 | 12.5 | 16.0 | 10.7 | 12.1 | 15.7 |
| 47 | 11.1 | 12.6 | 16.2 | 10.8 | 12.2 | 15.9 |
| 48 | 11.2 | 12.7 | 16.3 | 10.9 | 12.3 | 16.1 |
| 49 | 11.3 | 12.8 | 16.5 | 11.0 | 12.4 | 16.3 |
| 50 | 11.4 | 12.9 | 16.7 | 11.1 | 12.6 | 16.4 |
| 51 | 11.5 | 13.1 | 16.8 | 11.2 | 12.7 | 16.6 |
| 52 | 11.6 | 13.2 | 17.0 | 11.3 | 12.8 | 16.8 |
| 53 | 11.7 | 13.3 | 17.2 | 11.4 | 12.9 | 17.0 |
| 54 | 11.8 | 13.4 | 17.3 | 11.5 | 13.0 | 17.2 |
| 55 | 11.9 | 13.5 | 17.5 | 11.6 | 13.2 | 17.3 |
| 56 | 12.0 | 13.6 | 17.7 | 11.7 | 13.3 | 17.5 |
| 57 | 12.1 | 13.7 | 17.8 | 11.8 | 13.4 | 17.7 |
| 58 | 12.2 | 13.8 | 18.0 | 11.9 | 13.5 | 17.9 |
| 59 | 12.3 | 14.0 | 18.2 | 12.0 | 13.6 | 18.0 |
| 60 | 12.4 | 14.1 | 18.3 | 12.1 | 13.7 | 18.2 |
