# Tech research: speech-to-text, offline storage, compliance

Research date: 28 November 2026. Scope: a voice register for ASHA and Anganwadi workers. Workers speak in Hindi or Hinglish, and the app fills structured fields. Hard rule: `docker compose up` must work with no secret keys.

How to read the tags:

- **[V]** The fact is verified from the linked source.
- **[T]** We tested it ourselves on 28 Nov 2026. The method is given with the result.
- **[E]** This is our estimate. The derivation is shown, so treat the number as a planning range, not a measurement.

---

## 1. Browser Web Speech API (`SpeechRecognition` / `webkitSpeechRecognition`) with `hi-IN`

### 1.1 Browser support

| Browser | Status today | Source |
|---|---|---|
| Chrome desktop | Supported. Unprefixed `SpeechRecognition` since Chrome 139. `webkitSpeechRecognition` since Chrome 33. caniuse marks it "partial" (some attributes missing). [V] | [MDN BCD JSON](https://github.com/mdn/browser-compat-data/blob/main/api/SpeechRecognition.json), [caniuse](https://caniuse.com/speech-recognition) |
| Chrome Android | Supported, but partial. **`continuous` "can be set, but has no effect"** (crbug 41297427). `processLocally`, `available()` and `install()` are **not supported** on Android. [V] | [MDN BCD JSON](https://github.com/mdn/browser-compat-data/blob/main/api/SpeechRecognition.json) |
| Edge (Chromium) | The sources disagree. MDN BCD treats Edge as a mirror of Chrome. caniuse marks Edge 79–158 "not supported" and says the API is present "but no events for it appear to fire". Edge's own on-device model is only in Canary/Dev 150+ behind a flag. It supports 6 languages (en-US, de-DE, it-IT, pt-PT, es-ES, ko-KR). **There is no Hindi.** [V] | [caniuse data](https://github.com/Fyrd/caniuse/blob/main/features-json/speech-recognition.json), [Microsoft Learn](https://learn.microsoft.com/en-us/microsoft-edge/web-platform/speech-recognition-api) |
| Safari macOS 14.1+ / iOS 14.5+ | Partial support, prefixed `webkitSpeechRecognition` only. "Siri needs to be enabled". Not available in SafariViewController. `processLocally` is not supported. Hindi support was not verified. [V] | [caniuse data, note 4](https://github.com/Fyrd/caniuse/blob/main/features-json/speech-recognition.json), [MDN BCD JSON](https://github.com/mdn/browser-compat-data/blob/main/api/SpeechRecognition.json) |
| Firefox | Firefox 160 desktop (released 10 Nov 2026) ships **on-device only** recognition in 40 languages. There is no cloud recognition and no Android support. Mozilla's intent thread said version 161, and caniuse still lists "disabled by default", so the sources lag each other. We did not check whether Hindi is in the 40 languages. [V] | [MDN Firefox 160 notes](https://developer.mozilla.org/en-US/docs/Mozilla/Firefox/Releases/160), [Mozilla intent](https://groups.google.com/a/mozilla.org/g/dev-platform/c/6f4l8P9hO6o) |
| Samsung Internet | Partial support (prefixed), versions 4–31. Not tested with hi-IN. [V] | [caniuse](https://caniuse.com/speech-recognition) |

**Practical reading:** Chrome on Android is the only target that matters for the field. It works there in one-shot mode only. Plan a fallback for Firefox, iOS in-app webviews and offline use.

### 1.2 Does it need the network? On-device mode

- **Default mode is cloud.** "On some browsers, speech recognition uses a server-based recognition engine by default... recognition won't work offline unless you require on-device recognition using `processLocally`." [V] [MDN SpeechRecognition](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition)
- **Chrome on-device status:** It shipped in Chrome 139 on desktop ([chromestatus](https://chromestatus.com/feature/6090916291674112)). The intent covered Windows, Mac and Linux first ([blink-dev intent](https://groups.google.com/a/chromium.org/g/blink-dev/c/VNOok2dbmHM)). In Aug 2025 it was disabled on ChromeOS because the implementation was incomplete ([Chromium thread](https://groups.google.com/a/chromium.org/g/chrome-ai-dev-preview-discuss/c/Rlyc2uAsFCY)). It is not on Android ([BCD](https://github.com/mdn/browser-compat-data/blob/main/api/SpeechRecognition.json)). [V]
- **API shape:** `SpeechRecognition.available({langs, processLocally, quality})` resolves to `available`, `downloadable`, `downloading` or `unavailable`. `install()` downloads the language packs. For privacy, `available()` reports `downloadable` until the site calls `install()`. `quality` takes `command`, `dictation` or `conversation`. If `processLocally=true` and no pack is installed, `start()` fails with `service-not-allowed`. [V] [MDN available()](https://developer.mozilla.org/docs/Web/API/SpeechRecognition/available_static). Chrome's intent to ship the `quality` option targets Chrome 150 ([blink-dev](https://groups.google.com/a/chromium.org/g/blink-dev/c/P8P-x7AnC6I)). [V]
- **Hindi on-device: yes on desktop, at the "command" quality level.**
  - The Chromium on-device engine (SODA) has a `kHiIn` / `"hi-IN"` language pack in [`components/soda/constants.h`](https://chromium.googlesource.com/chromium/src/+/main/components/soda/constants.h). [V]
  - [T] We ran headless Chromium 155 on macOS. With `processLocally:true`:
    - `hi-IN` and `en-IN` returned `downloadable` at `command`. `ta-IN`, `bn-IN`, `sw-KE` and `xx-XX` returned `unavailable`, so the probe does tell languages apart.
    - At `conversation`, `hi-IN` returned `unavailable`.
    - At `dictation`, there was no answer within 5 s.
    - `install()` needs a user gesture. After a click it stayed at `downloading` for more than 9 minutes in headless mode. **So we did not test on-device Hindi transcription quality.**
- **Bottom line:** On Android Chrome, the Web Speech path always needs the network. Audio goes to Google.

### 1.3 Is HTTPS required?

- **Yes.** Chrome removed Speech Recognition from insecure origins. "Sites using the Speech Recognition API must already be on secure origins because the API requires access to the microphone." [V] [blink-dev intent, 2017](https://groups.google.com/a/chromium.org/d/msg/blink-dev/PdGY39MAaeM/LTaCl_f4AQAJ)
- **localhost is exempt.** `http://localhost`, `127.0.0.0/8`, `::1`, `*.localhost` and `file://` count as secure contexts. [V] [MDN Secure contexts](https://developer.mozilla.org/en-US/docs/Web/Security/Secure_Contexts)
- **Consequence for the demo:** a phone that opens `http://192.168.x.x:3000` from your laptop is **not** a secure context. The microphone, Web Speech and the service worker will all fail. There are two fixes:
  - Put a TLS proxy (for example Caddy with its internal CA) in the compose file.
  - Use Chrome DevTools port forwarding, so the phone loads `localhost`. See [Chrome docs](https://developer.chrome.com/docs/devtools/remote-debugging/local-server).

### 1.4 Does continuous mode stop after silence or after a time limit?

The current Chromium source ([`speech_recognizer_impl.cc` on main](https://chromium.googlesource.com/chromium/src/+/main/content/browser/speech/speech_recognizer_impl.cc)) sets these limits [V]:

- **One-shot (`continuous=false`):** the session ends after **0.5 s of silence** if the speech so far is shorter than 3 s. It ends after **1 s of silence** if the speech is 3 s or longer.
- **Continuous:** the session ends after **15 s of silence**.
- **No speech at all:** `kNoSpeechTimeoutMs = 8000` gives a `no-speech` error after 8 s ([header](https://chromium.googlesource.com/chromium/src/+/main/content/browser/speech/speech_recognizer_impl.h)).
- **No documented cap on total length.** Developers have reported cut-offs at about 1 minute ([W3C list, 2015](https://lists.w3.org/Archives/Public/public-speech-api/2015May/0000.html)), but this is not documented.
- **Android uses a different path.** `continuous` has no effect there (§1.1), so expect each session to end after one utterance.
- **Design consequence:** use one-shot recognition per prompt or per field. Restart in `onend`. Show a visible "listening" state. Health workers pause while reading devices, so a 1 s pause will end a one-shot session.

### 1.5 Output format: digits, script and Hinglish (our test)

**[T] Method:**

- We made two clips with macOS TTS (voice "Lekha", hi_IN) and converted them to 16 kHz mono WAV.
- We decoded each clip with WebAudio into a `MediaStreamTrack` and passed it to `recognition.start(track)`.
- Browser: Google Chrome 158, headless, cloud recognition (no `processLocally`), `continuous=true`.
- TTS audio is clean, so this shows the **output format, not field accuracy**.

| Input (spoken) | `lang` | Chrome result (top alternative, confidence) |
|---|---|---|
| "सुनीता देवी, उम्र अट्ठाईस साल, वज़न अट्ठावन किलो, बीपी एक सौ बीस बटा अस्सी, हीमोग्लोबिन नौ पॉइंट पाँच" | hi-IN | `सुनीता देवी उम्र 28 साल वजन 58 किलो बीपी 120 बात 80 हीमोग्लोबिन 9.5` (0.90). The second alternative ended "9 पॉइंट 5". |
| "मरीज़ को fever है, आयरन की टैबलेट दी, अगली visit पंद्रह तारीख को" | hi-IN | `मरीज को फीवर है आयरन की टेबलेट दे अगली विजिट 15 तारीख को` (0.91) |
| same Hinglish clip | en-IN | `marij ko fever hai iron Ki tablet Di Agali visit 15 tarikh ko` (0.88) |

Findings:

- **Numbers come back as digits** with `hi-IN`: 28, 58, 120, 80, 9.5, 15. [T]
- **Script is Devanagari** with `hi-IN`. English words are **transliterated into Devanagari** (फीवर, विजिट, टेबलेट, बीपी). With `en-IN`, the **whole sentence is romanised**. [T]
- **Domain error seen:** "बटा" (the "/" in 120/80) was heard as "बात". The parser should accept `बात|बटा|बटे|by|/` between two BP numbers. [T]
- Google's own research names inconsistent script for English words in Hindi transcripts as a known problem. The same word can appear in Devanagari or Latin script. [V] [Emond et al., SLT 2018, Google](https://research.google/pubs/transliteration-based-approaches-to-improve-code-switched-speech-recognition-performance/)
- **Accuracy evidence:** We found no published WER for Chrome's Web Speech `hi-IN`, and the backing model is undocumented. The nearest Google figures are below [V]. They are not the same product as Web Speech.
  - Google Cloud STT: 23.9 % average WER over 7 Hindi benchmarks in AI4Bharat's Vistaar ([Vistaar README](https://github.com/AI4Bharat/vistaar)).
  - Google Chirp: 22.3 % WER on LAHAJA multi-accent Hindi ([LAHAJA paper](https://www.researchgate.net/publication/383279926_LAHAJA_A_Robust_Multi-accent_Benchmark_for_Evaluating_Hindi_ASR_Systems)).

### 1.6 Cost, quota, and whether Google permits this use

- **No key and no charge for web pages.** A Google engineer wrote: "Use of the Web Speech API in Chrome does NOT have such a limit." The 50 requests/day quota belongs to a separate Speech API meant for Chromium development. [V] [W3C public-speech-api, Glen Shires](https://lists.w3.org/Archives/Public/public-speech-api/2014Dec/0003.html)
- **Chromium forks do not get speech for free.** Custom builds need their own Google API keys, and "a number of the APIs will have no or very limited quota". [V] [chromium.org API keys](https://www.chromium.org/developers/how-tos/api-keys/)
- **Terms:** We found no website-facing terms of service, SLA or published quota for Web Speech in Chrome. Google's retired 2014 Chrome privacy notice said speech input sends an audio recording to Google ([archive](https://www.google.com/chrome/privacy/archive/20140826/index.html)). Use is allowed in practice, but nothing is guaranteed: no SLA, no data-processing contract and no deprecation notice period. That matters for DPDP (§5).

---

## 2. Keyless self-hosted Hindi STT on CPU (Docker)

### 2.1 Facts per engine

| Engine | Size / RAM | Licence | Hindi WER (test set) | CPU speed evidence |
|---|---|---|---|---|
| **Vosk `vosk-model-small-hi-0.22`** | 42 MB; small models need about 300 MB RAM | Apache-2.0 | 20.89 (IITM), 24.72 (MUCS) | Small English model: RTF 0.07 on a Ryzen 9 3950X, 0.28 on a Raspberry Pi 4 ([measurement](https://vosk.davalan.fr/en/)). One recognizer uses one core ([maintainer](https://github.com/alphacep/vosk-api/issues/498)). |
| **Vosk `vosk-model-hi-0.22`** | 1.5 GB disk; big models need "up to 16Gb in memory" | Apache-2.0 | 14.85 (Common Voice), 14.83 (IITM), 13.11 (MUCS) | No Hindi RTF published. Vosk recommends i7, Ryzen or AWS c5a-class CPUs for big models. |
| **faster-whisper `small`** (244M params) | int8 used 1,477 MB RAM in the benchmark | MIT ([HF](https://huggingface.co/Systran/faster-whisper-small)) | Whisper small: FLEURS **38.4**, Common Voice 9 **43.6** | 13 min of audio took **1 min 42 s** (int8, beam 5, 8 threads, i7-12700K), and 51 s with `batch_size=8` |
| **faster-whisper `medium`** (769M params) | about 2 GB | MIT | Whisper medium: FLEURS **26.8**, CV9 **31.5** (large-v2: 21.5 / 21.9) | Not benchmarked on CPU in the README. Compute is about 3× small. |
| **AI4Bharat IndicWhisper** (Hindi, Whisper-medium fine-tune) | Same as medium (`whisper-medium-hi_alldata_multigpu`) | MIT | Kathbath **10.3**; average **13.6** over 7 Hindi benchmarks. Google STT: 23.9 on the same set. | Same compute as medium. Must be converted to CTranslate2 for faster-whisper. |
| **AI4Bharat IndicConformer Hindi** (`indicconformer_stt_hi_hybrid_ctc_rnnt_large`) | 120M params; needs AI4Bharat's NeMo fork | MIT. **HF-gated** (auto-approve, but download needs a Hugging Face login) | Sibling `indic-conformer-600m-multilingual` (MIT, ships ONNX): **13.2** on Vaani Hindi | No CPU RTF published. It is CTC/RNNT and non-autoregressive, with no 30 s padding. The model card now recommends the newer "Indic-Transcribe". |
| **whisper.cpp** | small 466 MiB disk / about 852 MB RAM; medium 1.5 GiB / about 2.1 GB | MIT | Same as Whisper | small: 13 min took 2 min 05 s (fp32, 8 threads, same benchmark). Ships `whisper-server` with an OpenAI-like HTTP API. |

Sources for the table:

- Vosk: [Vosk models](https://alphacephei.com/vosk/models)
- faster-whisper speed: [faster-whisper README](https://github.com/SYSTRAN/faster-whisper)
- Whisper WER: [Whisper paper, Tables 11 and 13](https://arxiv.org/abs/2212.04356)
- IndicWhisper: [Vistaar README](https://github.com/AI4Bharat/vistaar)
- IndicConformer Hindi: [IndicConformer hi card](https://huggingface.co/ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large)
- IndicConformer 600M: [600M card](https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual)
- whisper.cpp: [whisper.cpp README](https://github.com/ggml-org/whisper.cpp)

Notes:

- WERs above come from different test sets. Compare within one row, not across rows. All are **[V]**.
- **Numbers as words:** expect Hindi number words, not digits, from Whisper-family and Kaldi-family models. Example: a Whisper Hindi fine-tune writes numbers as words and "emitted no Latin... and no digits" ([model card](https://huggingface.co/zindagi-technologies/whisper-small-hindi)). An ASHA-tool author reports Whisper outputs "एक सौ दस बटा सत्तर" for 110/70 ([dev.to](https://dev.to/tushar9802/whisper-transcribes-spoken-hindi-numbers-as-words-not-digits-so-i-made-a-library-to-convert-them-3m95)). **Budget for a Hindi number-word to digit normaliser on the server path.** We did not test Vosk's output format.
- **Keyless packaging:** Vosk, faster-whisper and whisper.cpp weights download without a login. IndicConformer needs an HF token, so mirror its MIT weights into the image instead. Otherwise `docker compose up` breaks the no-keys rule.
- **In-browser option:** [`vosk-browser`](https://github.com/ccoreilly/vosk-browser) (Apache-2.0) runs Vosk in WebAssembly. With the 42 MB Hindi model it gives offline STT with no server. Risk: the last npm release is 0.0.8, from Dec 2022.

### 2.2 Concurrent users per 4-vCPU box (10–20 s clips) [E]

Assumptions:

- Mean clip length is 15 s.
- One active user records **1 clip every 3 minutes**, which is 0.33 clips per user per minute.
- Target utilisation is 70 %, so 2.8 of the 4 vCPUs are usable.
- A cloud vCPU is a hyperthread, about 1.5–2× slower than an i7-12700K P-core.

| Engine | Cost per 15 s clip | Clips/min per box | Users per box at 1 clip / 3 min |
|---|---|---|---|
| Vosk small-hi | RTF ≈ 0.15 per core → about 2.3 vCPU-s | **about 75** | **about 220** |
| Vosk hi-0.22 (big) | RTF ≈ 0.4 per core (assumed) → about 6 vCPU-s | about 28 | about 85 (RAM is the likely limit) |
| faster-whisper small int8 | 25–60 vCPU-s (see derivation) | **3–7** | **8–20** |
| faster-whisper medium / IndicWhisper | about 3× small → 75–180 vCPU-s | 1–2 | 3–7 |
| IndicConformer 120M (CTC) | 2–5 vCPU-s (FLOP estimate, unbenchmarked) | 35–85 | 100–250 |
| whisper.cpp small | similar to faster-whisper small (2 min 05 s vs 1 min 42 s) | 3–6 | 9–18 |

How the Whisper figure is derived:

- The benchmark took 102 s × 8 threads for 780 s of audio. That is about 1.05 thread-seconds per audio-second on a desktop CPU.
- Whisper pads every input to a 30 s window, so a 15 s clip pays for most of a 30 s window.
- So one clip costs about 15–30 thread-s on the desktop CPU, or 25–60 vCPU-s on cloud vCPUs.
- Batched inference (`batch_size=8`) roughly doubled throughput in the README. That raises the ceiling, but not into the hundreds of users.

---

## 3. Cloud STT with a key

### 3.1 Sarvam AI (Saarika / Saaras)

- **Models:** **Saarika v2.5 is deprecated**. Sarvam says to use `saaras:v4` with `mode="transcribe"` instead. [V] [Saarika page](https://docs.sarvam.ai/api/getting-started/models/saarika)
- **REST shape:**
  - Endpoint: `POST https://api.sarvam.ai/speech-to-text`, `multipart/form-data`.
  - Auth: header `api-subscription-key`.
  - Fields: `file` (WAV/MP3/AAC/OGG/OPUS/FLAC/WebM and more), `model=saaras:v4`, `mode`, `language_code` (`hi-IN`, …, or `unknown` for auto-detect), `with_timestamps`. [V] [API reference](https://docs.sarvam.ai/api-reference/speech-to-text/transcribe)
  - Limits: REST takes **≤ 30 s** per request. The Batch API takes up to 2 h per file. A WebSocket streaming API also exists. [V] [Saaras page](https://docs.sarvam.ai/api/api-guides-tutorials/models/saaras)
- **Languages:** 22 Indian languages plus English, with automatic detection. [V] (same page)
- **Hinglish support:** five output modes. Sarvam's own example shows the difference:
  - `codemix`: `मेरा phone number है 9840950950` (English in Latin script, Hindi in Devanagari, digits).
  - `transcribe`: native script with number normalisation.
  - `translit`: Roman script.
  - `verbatim`: numbers as words.
  - `translate`: English output.
  - `keyterms` accepts up to 50 domain terms. Use it for "ANC", "IFA", "Hb" and similar. [V] (same page)
- **Price, per minute, billed per second, excluding GST** [V] ([pricing](https://docs.sarvam.ai/api/getting-started/pricing), [sarvam.ai/api-pricing](https://www.sarvam.ai/api-pricing)):

  | Plan | Monthly fee | Price per minute | Price per hour |
  |---|---|---|---|
  | Pay as you go | none | ₹0.49 | ₹29.40 |
  | Pro | ₹9,999 | ₹0.45 | ₹27.00 |
  | Growth | ₹49,999 | ₹0.41 | ₹24.60 |
  | Business | — | ₹0.38 | ₹22.80 |

  New accounts get ₹100 of free credits.
- **Rate limits** [V] (same pricing page):

  | Plan | REST | WebSocket |
  |---|---|---|
  | Pay as you go | 60 req/min | 20 concurrent |
  | Pro | 100 req/min | 100 concurrent |
  | Growth | 4,000 req/min | 100 concurrent |

### 3.2 Bhashini / ULCA

- **Access:**
  1. Register at `bhashini.gov.in/ulca/user/register` and verify your email.
  2. Generate an API key in "My Profile". You get a **max of 5 keys**, plus a `userID`. [V] [Bhashini onboarding docs](https://bhashini.gitbook.io/bhashini-apis/pre-requisites-and-onboarding)
  - The current portal also lists an organisation "Review & Approval" step before you get dashboard access. [V] [bhashini.gov.in](https://bhashini.gov.in/)
- **Call flow:**
  1. Optional pipeline search.
  2. Send the **Pipeline Config** call with headers `userID` and `ulcaApiKey` to `meity-auth.ulcacontrib.org/ulca/apis/v0/model/getModelsPipeline`.
  3. Send the **Pipeline Compute** call to the returned callback URL, with the returned `Authorization` token. [V] [Bhashini API overview](https://bhashini.gitbook.io/bhashini-apis), [config call](https://dibd-bhashini.gitbook.io/bhashini-apis/pipeline-config-call)
- **Free?** Only for proof of concept: "Usage of these APIs shall be for the purposes of PoC only… [for] production systems or [if] charging end-users, please reach out to Bhashini team for the paid version". [V] [Bhashini API overview](https://bhashini.gitbook.io/bhashini-apis)
- **Quality:** The ASR models come from AI4Bharat, IIT Madras, CDAC and others. We found **no independent Hinglish benchmark** of the Bhashini endpoint.

### 3.3 Google Cloud Speech-to-Text, hi-IN

- **v2 standard recognition:** $0.016/min for the first 500k min/month, which is **$0.96/hour**. The price falls to $0.004/min above 2M min. Dynamic batch (not real-time) costs $0.003/min. [V] [pricing](https://cloud.google.com/speech-to-text/pricing)
- **v1:** the first 60 min/month are free. After that it costs $0.016/min with data logging or $0.024/min without. [V] (same page)
- **hi-IN models in the v2 table** [V] [supported languages](https://cloud.google.com/speech-to-text/v2/docs/speech-to-text-supported-languages):
  - `chirp_3` in `us` and `eu`.
  - `chirp_2` and `chirp` in `us-central1`, `europe-west4` and `asia-southeast1`.
  - `long`, `short`, `telephony` and `telephony_short` in `global`, `us` and `eu`.
  - **There is no `asia-south1` (Mumbai) entry for hi-IN**, so audio is processed outside India.

### 3.4 Which has the best Hinglish results?

| Evidence | Sarvam | Google | Notes |
|---|---|---|---|
| SquadStack, 863 real Hinglish telesales calls, 8 kHz ([HF dataset card](https://huggingface.co/datasets/Squadstack/conversational-streaming-asr-benchmark)) | Saaras v4: semantic WER **10.84**, raw 33.25 | Chirp 3: 12.47 / 34.03; Gemini 3.5 Transcribe: 11.93 / 35.82 | Same pipeline for all systems. The publisher also ranks its own in-house models. |
| Clinical interviews in Hindi, India ([arXiv 2512.10967](https://arxiv.org/abs/2512.10967)) | **39.03 %** WER (but 39 % insertions, a sign of hallucination) | Google STT: 85.55 % (75.6 % deletions) | Long-form audio. Gemini scored 18.52 %, IndicWhisper 70.3 %. |
| Humyn Labs BRIDGE, conversational, multi-language ([report](https://humynlabs.ai/bridge/ASR/2.0)) | saaras v3: 24.3 % | Chirp 3: 27.6 % | Run by a vendor. Both lose 6–8 points to writing English words in local script. |
| Bhashini | — | — | No independent Hinglish benchmark found. |

**Verdict [V+E]:** Of the three, **Sarvam Saaras v4 has the best evidence for Hinglish.** It also has the only explicit `codemix` output (English in Latin script, digits). Google Chirp 3 is close on telephony Hinglish. Bhashini has not been measured. Test all of them on 30–50 of your own ASHA-style clips before choosing.

---

## 4. Client-side offline storage (Android Chrome)

- **localStorage:** 5 MiB per origin (10 MiB together with sessionStorage). Strings only. Synchronous, so it blocks the main thread. Not available in service workers. Use it only for tiny settings. [V] [MDN quotas](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria), [web.dev](https://web.dev/articles/storage-for-the-web)
- **IndexedDB, Cache Storage and OPFS:**
  - Quota: in Chromium (Chrome and Edge, including Android), one origin can use **up to 60 % of total disk**, in both best-effort and persistent modes. [V] [MDN quotas](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria)
  - Smaller in some modes: incognito gives about 5 % of disk. "Clear cookies and site data when you close all windows" caps the quota at about 300 MB. [V] [web.dev](https://web.dev/articles/storage-for-the-web)
  - Persistence: storage is best-effort by default. `navigator.storage.persist()` is granted or denied by Chrome **without a prompt**, based on how much the user engages with the site. Chrome's research says eviction is very rare for sites people visit regularly. Use `navigator.storage.estimate()` to check space. [V] [MDN quotas](https://developer.mozilla.org/en-US/docs/Web/API/Storage_API/Storage_quotas_and_eviction_criteria)
- **Audio budget [E]:**
  - A 15 s Opus clip at 24 kbps (MediaRecorder WebM/Opus) is about 45 KB.
  - The same clip as 16 kHz 16-bit WAV is 480 KB.
  - So 1,000 queued clips need about 45 MB as Opus, or 480 MB as WAV. **Store Opus. Transcode on the server.**
- **App shell:**
  - Pre-cache the HTML, JS, CSS and icons in Cache Storage from the service worker. Use cache-first for the shell and network-first for API reads. [V] [Chrome Workbox caching strategies](https://developer.chrome.com/docs/workbox/caching-strategies-overview)
  - Keep visit records and audio blobs in an IndexedDB outbox. [V] [web.dev](https://web.dev/articles/storage-for-the-web)
  - Flush the outbox with the **Background Sync API**. It is Chromium-only (not Baseline) and needs a secure context, so also flush on the `online` event and on app open. [V] [MDN Background Sync](https://developer.mozilla.org/en-US/docs/Web/API/Background_Synchronization_API)
  - Service workers also need HTTPS or localhost (§1.3).

---

## 5. Compliance: DPDP Act 2023, DPDP Rules 2025, ABDM

### 5.1 Status and timeline

- **Notification:** the Rules were notified on 13 Nov 2025 (gazette G.S.R. 846(E)), and PIB gives 14 Nov 2025. The Act's commencement notice is G.S.R. 843(E). [V] [Rules PDF (MeitY)](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf), [commencement gazette](https://egazette.gov.in/WriteReadData/2025/267647.pdf), [PIB](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2190655&lang=1&reg=3)
- **Phases** [V] ([commencement gazette](https://egazette.gov.in/WriteReadData/2025/267647.pdf), Rule 1 of the [Rules PDF](https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf)):
  - **Immediately:** the Data Protection Board provisions.
  - **After 1 year (Nov 2026):** Consent Manager registration.
  - **After 18 months (about 13 May 2027):** the core duties come into force. These are sections 3–17 of the Act (notice, consent, legitimate uses, fiduciary duties, children, rights, cross-border transfer) and Rules 3 and 5–16.
  - **So today the core duties are not yet enforceable. They will be before any realistic production rollout.**
- **Health data has no special category in the DPDP Act.** The word "sensitive" does not appear in the Act. Health data gets the same duties as other personal data. ABDM's policy does have a sensitive category (§5.6). [V] [DPDP Act PDF](https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf)

### 5.2 Lawful basis and consent

- **Consent (s.6(1)):** consent must be "free, specific, informed, unconditional and unambiguous with a clear affirmative action". It must be limited to the data needed for the specified purpose. It must be as easy to withdraw as it was to give. [V] [Act](https://www.meity.gov.in/static/uploads/2024/06/2bf1f0e9f04e6fb4f8fef35e82c42aa5.pdf)
- **Notice (s.5 and Rule 3):**
  - It must stand alone and use plain language.
  - It must give an **itemised list of the personal data** and the **specified purpose**.
  - It must give a link or other means to withdraw consent, exercise rights and complain to the Board.
  - It can be in English or any Eighth-Schedule language. **Show it in Hindi and read it aloud for low-literacy beneficiaries.** [V] (Act; Rules PDF)
- **Legitimate uses without consent (s.7)** [V] (Act; Rule 5 in the Rules PDF):
  - **(b) State benefits.** The State and its instrumentalities may process data to provide a subsidy, benefit or service in two cases: the person has consented to any State benefit before, or the data is in a notified State database. The Rule 5 / Second Schedule standards apply: lawful, purpose-limited, minimised, accurate, retained only as needed, secured, the person is informed with a contact and a link, and someone is accountable.
  - **(c) State functions** under law.
  - **(f) Medical emergency.**
  - **(g) Epidemic or public-health threat.**
  - **ASHA (NHM) and Anganwadi (ICDS/POSHAN) are State programmes.** If a State department deploys the app, it can rely on s.7(b)/(c). **A hackathon team is not the State**, so it must rely on consent.
- **Purpose limitation:** consent covers only the specified purpose (s.6(1)). The Second Schedule (c) and (e) add data minimisation and retention limits for State processing. [V]
- **Children (s.9 and Rule 10):**
  - You need verifiable consent from the parent.
  - You must not track children, monitor their behaviour, or target ads at them.
  - **Exemptions (Rule 12 and Fourth Schedule):** clinical establishments and healthcare professionals giving health services to the child; State subsidies or benefits to the child under s.7(b); and legal duties carried out in the child's interest. Under-5 growth records and immunisation data fall here only when a State or health provider runs the app. [V] (Rules PDF)

### 5.3 Processors, security, retention

- **Processors (s.8(2)):** a Data Processor may be used "only under a valid contract". Rule 6(1)(f) requires security clauses in that contract. [V]
  - **Implication:** with Chrome Web Speech, the browser sends beneficiary audio to Google, and you have no contract with Google. That is acceptable for a demo with synthetic data. For production beneficiary data, it does not meet s.8(2). Use self-hosted STT, or a contracted processor (Sarvam, Google Cloud) with a data-processing agreement. **[E: legal reading, not legal advice]**
- **Security (Rule 6), minimum measures** [V] (Rules PDF):
  - encryption, obfuscation, masking or tokens;
  - access control;
  - logs and monitoring;
  - backups;
  - **keep logs and personal data for 1 year** so incidents can be investigated, unless another law says otherwise.
- **Retention (s.8(7)):** erase data when the purpose is no longer served, unless a law requires retention. The Third Schedule's fixed periods apply only to large e-commerce, gaming and social-media fiduciaries. [V]
- **Rights:** people can ask for access, correction, erasure, or name a nominee. Fiduciaries must respond **within 90 days**. [V] [PIB](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2190655&lang=1&reg=3)

### 5.4 Breach notice

- **DPDP Rule 7** [V] (Rules PDF):
  - Tell **each affected person** "without delay". Say what happened, the likely consequences, what you are doing, what they can do to protect themselves, and who to contact.
  - Tell the **Board** without delay.
  - Send the Board a **detailed report within 72 hours**: facts, cause, mitigation, who caused it, how you will prevent a repeat, and the notices sent to people.
- **CERT-In** (in force since 2022) [V] [CERT-In directions](https://www.cert-in.org.in/PDF/CERT-In_Directions_70B_28.04.2022.pdf):
  - Report a "Data Breach" or "Data Leak" **within 6 hours** of noticing it.
  - Keep ICT logs for **180 days, within India**.

### 5.5 Data localisation

- **DPDP s.16 uses a negative list.** Transfers abroad are allowed except to countries the Central Government notifies. Rule 15 adds compliance with government orders about giving data to foreign states. [V] (Act; Rules PDF)
- **Government programmes are stricter in practice.**
  - MeitY's cloud contract template says the provider "shall store all types of data (including… audio…) within the Indian Territory". [V] [MeitY cloud MSA](https://ambud.meity.gov.in/assets/web_assets/manual/Master_Service_Agreement_Procurement_of_Cloud_Services.pdf)
  - The POSHAN / ICDS-CAS (Anganwadi app) cloud tender says "No data/copy of data/Backup is stored outside the India". [V] [GeM bid](https://bidplus.gem.gov.in/bidding/bid/bidsla/3212267598400)
  - **So Google STT hi-IN, which has no India region (§3.3), is a poor fit for a State deployment.** Confirm where Sarvam processes data before signing a contract (not verified).

### 5.6 ABDM-specific

- **When it applies:** ABDM rules apply only if you integrate with ABDM: ABHA IDs, or registration as a Health Information Provider (HIP) or Health Information User (HIU). An HIU "will need to register with ABDM and obtain the access key". It needs certification, and sharing runs on consent artefacts from the HIE-CM. [V] [NHA HIP/HIU guidelines](https://abdm.gov.in/strapicms/uploads/HIP_HIU_Guidelines_f85df336ec.pdf), [ABDM M3 consent flow](https://docs.abdm.gov.in/docs/hiecm/v3/milestones/m3)
- **Health Data Management Policy** [V] [ABDM HDMP](https://abdm.gov.in/static/media/health_management_policy_bac9429a79.80f74bc3e039c00acd4f.pdf), [MediaNama on the 2022 revision](https://www.medianama.com/2022/06/223-new-health-data-management-policy/):
  - consent must be free, informed, specific, clear and withdrawable;
  - a privacy notice in every language the service is offered in;
  - purpose limitation;
  - federated storage, so records stay where they were created;
  - breaches reported to NDHM/ABDM, and since the 2022 revision also to the affected person.
- **For the prototype:** do not integrate ABDM. It needs credentials, which breaks the no-keys rule. Keep the data model FHIR-friendly and add an optional ABHA-number field, so integration is possible later.

---

## Recommendation

### Default keyless path (works with `docker compose up` and no `.env`)

1. **Primary STT is Web Speech in the browser.**
   - Settings: `lang='hi-IN'`, `continuous=false`, `interimResults=true`.
   - Run one prompt per field group and restart on `end`.
   - Output is Devanagari with digits [T]. The server does no STT work.
   - Needs network and HTTPS.
   - Label the screen: "audio is processed by your browser's speech service (Google)". **Use synthetic or demo beneficiaries only** (§5.3).
2. **Fallback STT is a server-side `stt` service running Vosk `small-hi-0.22`, baked into the image** (42 MB, Apache-2.0, no login).
   - It handles browsers without Web Speech, and queued offline recordings.
   - The client records Opus with `MediaRecorder`. The server transcodes to 16 kHz mono.
   - Add a Hindi number-word to digit normaliser and a BP pattern (`N (बटा|बात|by|/) N`).
   - Optional compose profile: `vosk-model-hi-0.22` (1.5 GB, WER about 13–15) for machines with enough RAM.
3. **Offline:**
   - A PWA shell in Cache Storage.
   - An IndexedDB outbox holding the record JSON and the Opus blob.
   - Flush with Background Sync, plus the `online` event and app open.
   - Request `navigator.storage.persist()`.
4. **Field extraction:** use deterministic rules on the transcript (digits, units, a Hindi/Hinglish keyword lexicon). This needs no key.

### Optional upgrade path (enabled only when the env var is set)

- `SARVAM_API_KEY`: `saaras:v4`, `mode=codemix` (or `transcribe`), with `keyterms` set to health vocabulary. This has the best Hinglish evidence (§3.4). Clips must be 30 s or shorter on REST.
- `BHASHINI_USER_ID` + `BHASHINI_API_KEY`: free for PoC only. Use it for government pilots.
- `GOOGLE_APPLICATION_CREDENTIALS`: Chirp 3. There is no India region, so avoid it for State deployments.
- A self-hosted GPU profile running IndicWhisper or IndicConformer gives the best open-model accuracy (Kathbath WER 10.3 / Vaani 13.2), but needs a GPU to serve 200 users.

### Capacity math for 200 concurrent users [E]

Assumptions:

- Mean clip length is 15 s.
- **Normal load:** 1 clip per user every 3 min. That is 66.7 clips/min, 1.11 clips/s, or **16.7 audio-seconds per second**.
- **Burst load:** 1 clip per user per minute. That is 200 clips/min, 3.33 clips/s, or **50 audio-s/s**.
- Boxes have 4 vCPU at 70 % target utilisation, so 2.8 usable cores.
- Formula: boxes = ⌈(clips/s × vCPU-s per clip) ÷ 2.8⌉.

| STT path | vCPU-s per clip | Normal load: cores → boxes | Burst load: cores → boxes | Notes |
|---|---|---|---|---|
| **Web Speech (default)** | 0 on the server | about 0 → **1 box** (API and DB only) | about 0 → **1 box** | The server only takes about 3 small JSON posts/s at burst. |
| **Vosk small-hi (fallback)** | about 2.3 | 2.5 → **1** | 7.5 → **3** | About 300 MB RAM per process. Model memory is shared across recognizers. |
| Vosk hi-0.22 (big) | about 6 | 6.7 → 3 | 20 → 8 | Big models can need up to 16 GB RAM. Check memory first. |
| faster-whisper small int8 | 25–60 | 28–67 → 10–24 | 83–200 → 30–72 | Not viable on CPU at 200 users. Fine for a 10–20 user demo. |
| IndicConformer 120M | 2–5 (unbenchmarked) | 2.2–5.6 → 1–2 | 6.7–17 → 3–6 | Benchmark it before relying on these numbers. |
| **Sarvam REST (upgrade)** | n/a | 67 req/min → **Pro** (100/min) is enough | 200 req/min → **Growth** (4,000/min), or queue on Pro | Pay-as-you-go (60/min) is too small even at normal load. |

**Cost check:**

- Assume 200 workers × 20 clips/day × 15 s. That is 1,000 audio-minutes per day.
- Sarvam, pay as you go: ₹490/day, about **₹14,700 per 30 days** excluding GST. On Pro that is ₹13,500 plus the ₹9,999 fee.
- Google v2 standard: $16/day, about **$480 per 30 days**.

**Conclusion:** The Web Speech default with a Vosk-small fallback serves 200 concurrent users on **one 4-vCPU box at normal load**. A burst of every user at once on the fallback path needs **up to 3 boxes**. Whisper-family models on CPU cannot reach 200 users. Use them only as an accuracy option for a GPU profile or for small demos.

### Open items to verify before the demo

- On-device `hi-IN` transcription quality in desktop Chrome. Our `install()` did not finish in headless mode.
- Web Speech behaviour on a real Android phone. We tested desktop Chrome 158 with TTS audio only.
- Vosk Hindi output format (number words?) and its real RTF on your target VM.
- Where Sarvam processes and stores data.
- Whether Firefox 160's 40 on-device languages include Hindi.
