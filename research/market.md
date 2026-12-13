# Research 2: competition, market, adoption, risks, moat (subagent report, 12 Dec 2026). [n] = source list at end.

1. COMPETITION
No one at state scale lets ASHAs/AWWs fill registers by speaking. Voice today = Q&A bots, IVR to mothers, doctor scribes. Closest threats: Piramal AMRIT, Qure.ai Aira, Wadhwani AI, Khushi Baby.
- Khushi Baby CHIP: ASHA platform, Rajasthan/Maharashtra/Karnataka, 85,000+ CHWs [1]; GoI sanctioned $13M [2]. No voice entry; "automated documentation" planned [3].
- ASHABot (Khushi Baby + Microsoft Research): WhatsApp Q&A, accepts voice notes; 11,000+ ASHAs [4]. Q&A only.
- Wadhwani AI: Shishu Maapan video newborn weighing, 471 ASHAs [5]; Cough Against TB 420K screened [7]; HealthVaani voice Q&A, $2.5M Google.org [8]; AgriAI Collect does voice data entry for farm records, 32,000 users [9].
- Piramal AMRIT FLW app (Bihar, Assam): lists speech-to-text entry [10]. Scale unverified.
- Qure.ai Aira: voice and register-photo capture; CE IIb; Africa, Bangladesh [11], UP pilot [12].
- Dimagi CommCare: 1M+ workers [13]; AI only for app builders [14]. Medic CHT: 182,636 CHWs, 24 countries [15]. No voice entry.
- Poshan Tracker: 13.99 lakh AWCs [16], 24 languages, voice output only [17]. ANMOL: ANM tablets, 28 states [18]. RCH portal behind both; U-WIN national since Oct 2024 [19].
- States: UP e-Kavach [20], 1.66 lakh ASHA phones [21]; TN runs a second app beside Poshan Tracker [22]; AP 15,000 ANM tablets [23]; Odisha ANMOL [24]; Maharashtra LOI for pro-bono voice Q&A, Apr 2026 [25].
- ARMMAN: Kilkari IVR 66M+ women, Mobile Academy 506,600+ ASHAs [26]; FormBharo voice agent fills enrolment forms by phone, pilot [27].
- Noora Health 26.5M reached, no voice entry [28]. Jacaranda 3.58M mothers [29], voice pilot for mothers only [30].
- Sarvam: voice agents for UIDAI [31], NHA (1.4M citizens, 6 days) [32], Odisha MoU Feb 2026 [33]. Citizen outreach.
- Bhashini: free govt ASR, 22+ languages incl. Bhojpuri, Bhili [34]; NHA-Bhashini MoU Jan 2026 [35].
- EkaCare: NHA voice scribe for doctors, Nov 2026 [36] (unverified).
- Abroad: Intron (African clinical ASR, $1.6M seed) [37]; voize (nursing voice notes, $9M seed) [38]; aiOla ($58M) [39]; Ureport form dictation [40].

2. MARKET
- BE 2026-27: NHM Rs 39,390 cr; Saksham Anganwadi/Poshan 2.0 Rs 23,100 cr [41]. PIP heads "203 IT interventions", "206 Innovations" [42].
- Workers: 10.29 lakh ASHAs [43]; 13.30 lakh AWWs [44]; 1.38 lakh CHOs [45].
- Pay: ASHA Rs 3,500/month [46] + up to Rs 1,000 [47]; AWW Rs 4,500 + Rs 500 [48].
- Devices: Poshan phone Rs 10,000 + GST, GeM only [49]; ~11 lakh AWW phones [50]; Rs 2,000/yr per AWC data [51]; WB Rs 200 cr for 1.7 lakh workers [53]. Most states give ASHAs no phone [54].
- Pain: ASHAs keep 10+ registers [55]; 50M CHW hours/month on data [56]; 46% of Chandigarh health workers spend >90 min/day on RCH entry [57].
Sizing at assumed Rs 50/worker/month (Rs 600/yr, 30% of data allowance):
- TAM 23.6 lakh x Rs 600 = Rs 142 cr/yr (0.23% of NHM+Poshan). SAM (already on govt phones: ~11 lakh AWW + 1.66 lakh UP ASHA) = Rs 76 cr/yr. SOM 3 yr: one Rajasthan-size state (70,000 ASHAs) = Rs 4.2 cr ARR.
- Govt contract benchmark: CHIP $13M for ~70,000 ASHAs (~$186 each).
- Expansion: 5.51 lakh ration dealers [58], CHOs; ANM/MFI/bank-agent counts unverified.

3. ADOPTION PATH
- PIP: state proposes, NPCC appraises, RoP approves, yearly [42]. Kilkari got into 4 state PIPs and 3 state budgets [26].
- GeM Startup Runway waives turnover/experience/EMD [59]; GFR: direct buy to Rs 50,000, L1 to Rs 30 lakh [60].
- Timelines: Khushi Baby 2014 -> Rajasthan statewide 2020 (~6 yr) [56]. UP e-Kavach pilot Jul 2021 -> 80,000 phones Dec 2021 (~6 months). Karnataka chose Khushi Baby by bid + pilot; 5-year MoUs [61]. Pro-bono LOI = cheapest door [25].
- Funders: Gavi $1M [2], Google.org [8], ICONIQ $100M [1].

4. RISKS AND MITIGATIONS
- DPDP: Rules notified 13 Nov 2025; most duties from ~13 May 2027 [63][64]. Children need parental consent, but Fourth Schedule exempts healthcare providers and publicly funded services [63]. Fines to Rs 250 cr [65]. Mitigate: be the state's processor; India hosting; audit log.
- ABDM: ABHA linking needs milestones/audit [66]. Mitigate: feed ANMOL/Poshan Tracker which already create ABHA.
- Wrong extraction: FormBharo real speech cut form completion up to ~41 points; rules recovered many errors [27]. Mitigate: read-back, range checks, worker confirms, err toward referral.
- Govt APIs: no public write API found (unverified). Mitigate: state MoU or open platforms (CHIP on Open Health Stack, AMRIT).
- App fatigue: 89% say dual entry raised workload [57]; Telangana GPS protests 2025 [54]. Mitigate: replace a register, never add an app.
- LLM cost: 1,000-in/300-out call $0.00025 Haiku vs $0.01 Opus. 10 visits/day x 25 days: $0.06/worker/month on Haiku, $0.56 if 20% escalate (excl thinking). Rule parser $0.
- Dialects: best WER farm-field Hindi 16.2%, Telugu 33.2%; Google 70.7% on Odia [69]; rural Bhojpuri women 29%+ [70]. Mitigate: confirm screen, per-language ASR, corrections as training data.
- Google browser speech: cloud; not offline on phones [71][72]. Mitigate: Bhashini fallback, record-then-transcribe, typing.

5. MOAT
- Data flywheel: every corrected row = labelled dialect-to-register pair (Intron investors cite this) [73].
- Library of every state's register schemas and thresholds.
- Cost floor: keyless parser wins L1 bids; small models + rules match frontier ones [27].
- In-system lock-in: PIP line, MoU, mandated-app integration [61].
- Published accuracy evidence (Khushi Baby RCT opened Rajasthan) [56].
Gap: incumbents can add voice; GitHub clones exist [74]. Pitch as the voice layer for their platforms.

SOURCES
1 https://www.khushibaby.org/
2 https://www.gavi.org/vaccineswork/revolutionising-immunisation-through-digital-healthcare-rajasthan-india
3 https://www.financialexpress.com/life/technology/a-bot-for-frontlinenbspworkers-to-do-their-jobs/3992406/
4 https://www.microsoft.com/en-us/research/video/lessons-from-deploying-healthbots-with-experts-in-the-loop/
5 https://www.wadhwaniai.org/impact/healthcare/shishu-maapan/
7 https://www.wadhwaniai.org/impact/healthcare/cough-against-tb/
8 https://blog.google/intl/en-in/company-news/outreach-initiatives/powering-indias-ai-progress/
9 https://www.lehsindia.org/wp-content/uploads/2025/12/Wadhwani_Annual-Report_2024_.pdf
10 https://amrit.piramalswasthya.org/products/front-line-worker-app/
11 https://www.africa-newsroom.com/press/qureais-clinical-decision-support-system-aira-among-worlds-first-to-win-class-iib-ce-certification?lang=en
12 https://www.financialexpress.com/business/news/freeing-up-health-workers-from-endless-paperwork/4087685/
13 https://commcare.dimagi.com/platform/
15 https://medic.org/2025-annual-report/
16 https://www.poshantracker.in/
17 https://www.pib.gov.in/PressReleasePage.aspx?PRID=2212747&lang=1&reg=3
18 https://rch.mohfw.gov.in/rch/Anmol_Status.aspx
22 https://theprint.in/ground-reports/tamil-nadus-anganwadi-workers-are-drowning-in-data-duties-apps-otps-digital-surveillance/2630552/
25 https://siddhdivyangfoundation.org/Broucher/Letter%20of%20Intent%20NHM.pdf
26 https://armman.org/wp-content/uploads/2025/11/ARMMAN-Annual-Report-2024-25.pdf
27 https://arxiv.org/html/2608.06027v1
32 https://www.sarvam.ai/stories/nha
34 https://dibd-bhashini.gitbook.io/bhashini-apis/available-models-for-usage
41 https://prsindia.org/files/budget/budget_parliament/2026/Analysis_of_Expenditure_2026-27.pdf
42 https://ncdc.mohfw.gov.in/uploads/pdf/NHM%20PIP%20Guidance%20Note%20FY2026-27.pdf
43 https://www.pib.gov.in/PressReleasePage.aspx?PRID=2096075
44 https://www.pib.gov.in/PressReleasePage.aspx?PRID=2307886&lang=2&reg=48
49 https://wcd.gov.in/documents/uploaded/Revised%20cost%20of%20Smartphone%20under%20POSHAN%20Abhiyaan%2018%20October%202023.pdf
50 https://www.pib.gov.in/PressReleasePage.aspx?PRID=1943762
53 https://timesofindia.indiatimes.com/city/kolkata/200-cr-for-health-workers-smartphones/articleshow/118188052.cms
56 https://ysph.yale.edu/news-article/khushi-baby-looks-ahead-after-a-decade-of-impact-in-india/
57 https://pmc.ncbi.nlm.nih.gov/articles/PMC12377784/
61 https://www.khushibaby.org/operating-model
63 https://dpdprules.org/rules/fourth-schedule
64 https://www.meity.gov.in/documents/act-and-policies/digital-personal-data-protection-rules-2025-gDOxUjMtQWa
69 https://arxiv.org/html/2602.03868v2
70 https://doi.org/10.21437/interspeech.2025-2734
73 https://www.linkedin.com/feed/update/urn:li:activity:7421839397169319936
74 https://github.com/Rituparno-Majumdar/voice-reporting-companion
