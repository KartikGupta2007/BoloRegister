"""Server-side speech. Optional: with no keys set, the app uses the browser's own speech recognition.

Speech to text: Sarvam saaras:v4 (code-mixed output, so English words stay in Latin script), then ElevenLabs
Scribe if Sarvam fails or is slow. Text to speech: Sarvam bulbul, cached, so a repeated question costs nothing.
"""
import base64
import hashlib
import json
import logging
import os

import httpx

log = logging.getLogger("boloregister.speech")
SARVAM = "https://api.sarvam.ai"
ELEVENLABS_STT = "https://api.elevenlabs.io/v1/speech-to-text"
# Register words speech engines tend to mishear; Sarvam biases recognition toward them.
KEYTERMS = ["BP", "Hb", "haemoglobin", "IFA", "MUAC", "Td", "ASHA", "Anganwadi", "THR", "albumin", "PHC", "ANC", "kilo"]
TTS_LANGS = {"en-IN", "hi-IN", "bn-IN", "mr-IN", "gu-IN", "pa-IN", "ta-IN", "te-IN", "kn-IN", "ml-IN", "od-IN"}
_EXT = {"webm": "webm", "mp4": "mp4", "ogg": "ogg", "mpeg": "mp3", "wav": "wav", "aac": "aac", "x-m4a": "m4a"}
_tts_cache: dict[str, bytes] = {}
_client: httpx.AsyncClient | None = None


class SpeechError(Exception):
    pass


def stt_enabled() -> bool:
    return bool(os.getenv("SARVAM_API_KEY") or os.getenv("ELEVENLABS_API_KEY"))


def tts_enabled() -> bool:
    return bool(os.getenv("SARVAM_API_KEY"))


def _http() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient()
    return _client


def _filename(mime: str) -> str:
    # iPhone Safari records audio/mp4, Chrome audio/webm;codecs=opus; the extension helps engines detect the codec
    sub = (mime or "").split(";")[0].split("/")[-1]
    return f"visit.{_EXT.get(sub, 'webm')}"


async def transcribe(audio: bytes, mime: str, lang: str, keyterms: list[str]) -> dict:
    """{"text", "language", "engine"}. lang is "auto" or a BCP-47 code like "hi-IN". Raises SpeechError if all fail."""
    failures = []
    if os.getenv("SARVAM_API_KEY"):
        try:
            return await _sarvam_stt(audio, mime, lang, keyterms)
        except (httpx.HTTPError, KeyError, ValueError, AttributeError, IndexError, TypeError) as e:
            failures.append(f"sarvam {type(e).__name__}")
            log.warning("Sarvam STT failed (%s), trying the next engine", type(e).__name__)
    if os.getenv("ELEVENLABS_API_KEY"):
        try:
            return await _elevenlabs_stt(audio, mime, lang)
        except (httpx.HTTPError, KeyError, ValueError, AttributeError, IndexError, TypeError) as e:
            failures.append(f"elevenlabs {type(e).__name__}")
            log.warning("ElevenLabs STT failed (%s)", type(e).__name__)
    raise SpeechError(", ".join(failures) or "no speech engine configured")


async def _sarvam_stt(audio: bytes, mime: str, lang: str, keyterms: list[str]) -> dict:
    r = await _http().post(
        f"{SARVAM}/speech-to-text", timeout=7.0,
        headers={"api-subscription-key": os.environ["SARVAM_API_KEY"]},
        files={"file": (_filename(mime), audio, mime or "audio/webm")},
        data={"model": "saaras:v4", "mode": "codemix", "language_code": "unknown" if lang == "auto" else lang,
              "keyterms": json.dumps(list(dict.fromkeys(keyterms))[:50], ensure_ascii=False)})
    r.raise_for_status()
    body = r.json()
    return {"text": body["transcript"].strip(), "language": body.get("language_code"), "engine": "sarvam"}


async def _elevenlabs_stt(audio: bytes, mime: str, lang: str) -> dict:
    data = {"model_id": "scribe_v2"}
    if lang != "auto":
        data["language_code"] = lang.split("-")[0]
    r = await _http().post(ELEVENLABS_STT, timeout=6.0, headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"]},
                           files={"file": (_filename(mime), audio, mime or "audio/webm")}, data=data)
    r.raise_for_status()
    body = r.json()
    code = body.get("language_code")
    return {"text": body["text"].strip(), "language": f"{code[:2]}-IN" if code else None, "engine": "elevenlabs"}


async def speak(text: str, lang: str) -> bytes:
    """MP3 of text read aloud. Raises httpx.HTTPError on failure."""
    key = hashlib.sha256(f"{lang}\n{text}".encode()).hexdigest()
    if key in _tts_cache:
        return _tts_cache[key]
    r = await _http().post(
        f"{SARVAM}/text-to-speech", timeout=8.0, headers={"api-subscription-key": os.environ["SARVAM_API_KEY"]},
        json={"text": text, "language_code": lang, "model": "bulbul:v3", "speaker": "priya", "output_audio_codec": "mp3"})
    r.raise_for_status()
    audio = base64.b64decode(r.json()["audios"][0])
    if len(_tts_cache) >= 500:  # shortcut: per-process FIFO cache; move to disk or Redis with several servers
        _tts_cache.pop(next(iter(_tts_cache)))
    _tts_cache[key] = audio
    return audio
