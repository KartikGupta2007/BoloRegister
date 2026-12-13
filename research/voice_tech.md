# Research 3: voice tech options (subagent report, 12 Dec 2026)

STT
- Sarvam Saaras v4 (default; Saarika gone). 23 languages. Modes: transcribe, translate, verbatim, translit, codemix (English words Latin, Indian words native script). REST: POST https://api.sarvam.ai/speech-to-text, header api-subscription-key, multipart: file, model=saaras:v4, mode, language_code ("unknown" = auto-detect, or hi-IN/ta-IN/...), keyterms (JSON array up to 50, v4 only). Accepts WAV, MP3, AAC, OGG, OPUS, FLAC, MP4/M4A, AMR, WebM, PCM. Response {request_id, transcript, language_code}. REST over 30 s audio = 400; batch API up to 2 h. Streaming WS needs linear16 PCM + header (server proxy). Price Rs 0.49/min; signup Rs 100 free credit. Latency unpublished.
- Sarvam Dictate (24 Nov 2026): Saaras v4 + LLM cleanup, Rs 0.50/min, up to 1 h. Endpoint not found (unverified).
- ElevenLabs Scribe: POST https://api.elevenlabs.io/v1/speech-to-text, header xi-api-key, multipart file + model_id "scribe_v2", optional language_code. Any format < 5 GB. $0.20/h batch. Free tier ~4.5-5 h. Realtime scribe_v3_live ~150 ms.
- Google Chirp 3: needs GCP service account; heavier setup. ~$0.016/min (unverified).
- Deepgram Nova-3 multilingual code-switching Hindi; bn, mr, ta, te, kn added Jan 2026. $0.0052/min; $200 free credit.
- AssemblyAI $0.21/h, Hindi per model unverified.
- AI4Bharat IndicConformer: needs GPU + NeMo fork; not feasible by tomorrow. Bhashini: approval needed; skip.
- Wispr Flow REST API exists: POST https://platform-api.wisprflow.ai/api/v1/dash/api, Bearer key, base64 16 kHz WAV, max 25 MB / 6 min, language array ISO-639-1. Key access/price/Hindi unverified. (Hackathon FAQ: Wispr API access will NOT be provided.)

TTS
- Sarvam Bulbul: POST https://api.sarvam.ai/text-to-speech, JSON {text (<=2500 chars), language_code, model "bulbul:v4-flash" or "bulbul:v3", speaker (must match model or 400), output_audio_codec "mp3"}; response audios[] base64. v4-flash: 10 languages incl. en-hi. Rs 2 / 1,000 chars.
- Google Chirp 3 HD hi-IN, ta-IN; $30/1M chars, 1M free/month.
- ElevenLabs Flash $0.04/1k chars; v3/v4 cover hi, bn, mr, ta, te.
- Browser speechSynthesis: Android lists languages even without installed voice (falls back to English voice, first utterance can take up to a minute); iOS hides downloadable voices. Unreliable on strangers' phones as the main voice-out.

AUDIO CAPTURE
- getUserMedia needs HTTPS + tap. iOS Safari 14.5-18.3 records only audio/mp4 (AAC); iOS 18.4+ also webm/opus. Chrome Android webm/opus; Firefox webm/ogg opus. isTypeSupported() can lie; wrap start() in try/catch. Sarvam accepts both: upload blob unchanged.

CHANNELS
- Phone/IVR: Bolna + Plivo Indian number $5/month (stretch only); Exotel/Plivo/Twilio need KYC: not in one day. WhatsApp Cloud API voice notes possible but test-number issues. Verdict: no phone channel tomorrow.

RECOMMENDED STACK
1. MediaRecorder blob -> FastAPI /stt -> Sarvam saaras:v4 mode=codemix with keyterms (IFA, MUAC, ANC, vaccine names). Auto-chunk at 25 s. Key stays server-side.
2. If Sarvam errors or > ~8 s: resend same blob to ElevenLabs scribe_v2.
3. Browser Web Speech only if both fail. 4. Typing always available; every field editable.
5. Offline: store blob in IndexedDB, transcribe on reconnect.
- Noisy hall: tap-to-start/tap-to-stop; show transcript before filling.
- Voice out: server writes one sentence (filled values + question for first missing field), Bulbul v4-flash mp3, then big "Tap to answer". Pre-generate/cache fixed missing-field questions per language. Fallback speechSynthesis only if getVoices() has the language, else show text.
- Test on iOS <18.4 and >=18.4, Android Chrome, Firefox; time Sarvam latency on venue Wi-Fi.
