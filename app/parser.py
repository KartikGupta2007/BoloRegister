"""Keyless rule-based extraction: spoken visit notes in Indian languages -> register fields.

Works on what Chrome's Web Speech API typically returns: native-script or Roman words, digits (ASCII or
native) or number words, no reliable punctuation. Hindi/Hinglish/English words are inline here; other
languages add theirs through app/lexicon/<lang>.json (schemas.LEXICONS), merged into the sets below. Number-centric: every number is placed into at
most one field, using the unit right after it ("58 किलो") or the nearest keyword before it ("वजन 58").
"""
import re
from datetime import date, timedelta
from functools import cache, lru_cache

from .schemas import DANGER_SIGNS_ANC, LEXICONS, VISIT_TYPES, lexicon_words

# Native digits -> ASCII: Devanagari, Bengali, Gurmukhi, Gujarati, Odia, Tamil, Telugu, Kannada, Malayalam
_DIGITS = str.maketrans({chr(base + i): str(i) for base in (0x966, 0x9E6, 0xA66, 0xAE6, 0xB66, 0xBE6, 0xC66, 0xCE6, 0xD66)
                         for i in range(10)})


@lru_cache(maxsize=16384)  # keywords repeat on every request; bounded because transcripts also pass through
def normalise(text: str) -> str:
    t = text.lower().translate(_DIGITS)
    return t.replace("़", "").replace("ँ", "ं")  # drop nukta, chandrabindu -> anusvara


def _n(words) -> set:
    return {normalise(w) for w in words}


_HINDI_1_100 = (
    "एक दो तीन चार पांच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस "
    "इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस "
    "छत्तीस सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस "
    "अड़तालीस उनचास पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ "
    "तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर "
    "सतहत्तर अठहत्तर उन्यासी अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे "
    "इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे"
).split()
NUM_WORDS = {normalise(w): float(i) for i, w in enumerate(_HINDI_1_100, start=1)}
NUM_WORDS.update({normalise(w): v for w, v in {
    "शून्य": 0, "पाँच": 5, "छः": 6, "छे": 6, "डेढ़": 1.5, "ढाई": 2.5, "सौ": 100,
    "ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5, "panch": 5, "chhe": 6, "saat": 7, "aath": 8, "nau": 9,
    "das": 10, "dedh": 1.5, "dhai": 2.5, "dhaai": 2.5,
    # ordinals ("छठा महीना"); Td handling reads पहला/दूसरा as dose 1/2 before this generic use
    "पहला": 1, "पहली": 1, "दूसरा": 2, "दूसरी": 2, "तीसरा": 3, "तीसरी": 3, "चौथा": 4, "चौथी": 4,
    "पांचवां": 5, "पांचवा": 5, "पांचवीं": 5, "छठा": 6, "छठी": 6, "छठवां": 6, "सातवां": 7, "सातवा": 7, "सातवीं": 7,
    "आठवां": 8, "आठवा": 8, "आठवीं": 8, "नौवां": 9, "नौवा": 9, "नवां": 9, "नौवीं": 9,
    "pehla": 1, "pahla": 1, "doosra": 2, "dusra": 2, "teesra": 3, "tisra": 3, "chautha": 4, "paanchva": 5,
    "paanchvan": 5, "chhatha": 6, "chhata": 6, "chhatva": 6, "saatva": 7, "saatvan": 7, "aathva": 8, "aathvan": 8,
    "nauva": 9, "nauvan": 9,
}.items()})
_EN_UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine".split())}
_EN_TEENS = {w: i for i, w in enumerate("ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(), start=10)}
_EN_TENS = {w: i * 10 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), start=2)}
_KILO = _n(["किलो", "केजी", "kg", "kilo"])
_GRAM = _n(["ग्राम", "gram", "grams", "gm"])
_FRACTION_PREFIX = {normalise(w): v for w, v in {
    "साढ़े": 0.5, "sadhe": 0.5, "saadhe": 0.5, "sade": 0.5, "saade": 0.5, "सवा": 0.25, "sawa": 0.25, "पौने": -0.25, "paune": -0.25}.items()}
_POINT = _n(["point", "पॉइंट", "प्वाइंट", "पॉइन्ट", "दशमलव", "dashamlav"])
CORRECTION = _n(["नहीं", "नही", "nahi", "nahin", "nai", "no", "sorry", "सॉरी", "मतलब", "matlab", "यानी", "yani",
                 "गलत", "galat", "बोला", "bola", "actually", "wait", "रुको", "ruko"])
# Sounds people make while thinking. Dropped before parsing, so "120 by um 80" still reads as BP.
_DISFLUENCY = _n(["um", "umm", "uh", "uhh", "uhm", "hmm", "hm", "er", "erm", "अं", "अम्म", "उम", "उम्म", "हम्म"])
_BP_KEYS = _n(["बीपी", "bp", "ब्लड", "प्रेशर", "pressure", "रक्तचाप"])
_BP_SEP = _n(["/", "बटा", "बात", "by", "बाय", "पर", "over", "ओवर", "on"])  # Chrome hears "बटा" as "बात"
FILLERS = _n(
    "है हैं था थी का की के को में मे से और एवं तो भी जी लगभग करीब अभी उसका उसकी उसके इसका इसकी हुआ हुई हो "
    "गया गयी गई दिया दी दिए लग वो वह hai hain tha thi ka ki ke ko me mein se aur to bhi ji lagbhag kareeb "
    "abhi uska uski hua hui ho gaya gayi diya di lag is was the of and a an about around approx her his "
    "आज aaj today अब ab ये यह yeh ye दोनों dono both ठीक theek thik fine ok okay".split())
_POSSESSIVE = _n(["का", "की", "के", "ka", "ki", "ke"])
_CHILD_WORDS = _n(["बेटी", "बेटा", "बच्चा", "बच्ची", "लड़का", "लड़की", "beti", "beta", "bachcha", "bachchi", "bacha",
                   "ladka", "ladki"])
_NAAM = _n(["नाम", "naam", "name"])
_BIRTH = _n(["जन्म", "janm", "janam", "born", "dob", "पैदा", "paida", "birth"])
_TD_ORDINAL = {**{w: "Td1" for w in _n(["पहला", "पहली", "first", "pehla", "pahla", "pehli", "1st"])},
               **{w: "Td2" for w in _n(["दूसरा", "दूसरी", "second", "doosra", "dusra", "doosri", "dusri", "2nd"])},
               **{w: "Td-Booster" for w in _n(["बूस्टर", "booster"])}}
_SEX = {**{w: "M" for w in _n(["लड़का", "बेटा", "ladka", "beta", "boy", "male"])},
        **{w: "F" for w in _n(["लड़की", "बेटी", "बच्ची", "ladki", "beti", "bachchi", "girl", "female"])}}
_ALB_WORDS = {**{w: "nil" for w in _n(["nil", "निल", "नील", "negative", "नेगेटिव", "निगेटिव", "नहीं", "nahi", "normal", "नॉर्मल"])},
              **{w: "trace" for w in _n(["trace", "ट्रेस"])}}
_YEAR_UNITS = _n(["साल", "वर्ष", "saal", "sal", "year", "years"])
_MONTH_UNITS = _n(["महीने", "महीना", "माह", "mahine", "mahina", "month", "months"])
_MONTHS = {}
for _i, _names in enumerate([
    "जनवरी january", "फरवरी february", "मार्च march", "अप्रैल april", "मई may", "जून june", "जुलाई july",
    "अगस्त august", "सितंबर सितम्बर september", "अक्टूबर अक्तूबर october", "नवंबर नवम्बर november",
    "दिसंबर दिसम्बर december"], start=1):  # no short forms: "jan", "mar" are Hinglish words
    for _w in _names.split():
        _MONTHS[normalise(_w)] = _i
_DAY_WORDS = _n(["दिन", "din", "days", "day"])
_LATER = _n(["बाद", "baad", "later", "mein", "में"])
_LATER_BEFORE = _n(["after", "in"])  # English order: "in 10 days"
_NEXT_WEEK = [normalise(p) for p in ["अगले हफ्ते", "अगले हफ़्ते", "अगले सप्ताह", "agle hafte", "next week"]]
_NEG_WORDS = ["नहीं", "नही", "nahi", "nahin", "nai", "no", "not"]
_NEG_BEFORE_WORDS = ["no", "not", "कोई", "koi", "बिना", "bina"]

# Other languages (app/lexicon/*.json)
NUM_WORDS.update({normalise(w): float(v) for lx in LEXICONS.values() for w, v in lx.get("numbers", {}).items()})
CORRECTION |= _n(lexicon_words("negation") + lexicon_words("correction"))
FILLERS |= _n(lexicon_words("fillers"))
_POSSESSIVE |= _n(lexicon_words("possessive"))
_CHILD_WORDS |= _n(lexicon_words("keywords.child"))
_NAAM |= _n(lexicon_words("keywords.name"))
_BIRTH |= _n(lexicon_words("birth"))
_BP_KEYS |= _n(lexicon_words("keywords.bp"))
_POINT |= _n(lexicon_words("units.point"))
_KILO |= _n(lexicon_words("units.kg"))
_GRAM |= _n(lexicon_words("units.gram"))
_YEAR_UNITS |= _n(lexicon_words("units.years"))
_MONTH_UNITS |= _n(lexicon_words("units.months"))
_DAY_WORDS |= _n(lexicon_words("units.days"))
_LATER |= _n(lexicon_words("units.later"))
_DAYS_LATER = _n(lexicon_words("units.days_later"))  # one word for "days later": Marathi दिवसांनी
_BP_SEP |= _n(lexicon_words("bp_sep"))
_FRACTION_PREFIX.update({normalise(w): float(v) for lx in LEXICONS.values() for w, v in lx.get("fractions", {}).items()})
_TD_ORDINAL.update({**{w: "Td1" for w in _n(lexicon_words("first"))}, **{w: "Td2" for w in _n(lexicon_words("second"))},
                    **{w: "Td-Booster" for w in _n(lexicon_words("booster"))}})
_SEX.update({**{w: "M" for w in _n(lexicon_words("boy"))}, **{w: "F" for w in _n(lexicon_words("girl"))}})
_ALB_WORDS.update({**{w: "nil" for w in _n(lexicon_words("albumin_nil"))},
                   **{w: "trace" for w in _n(lexicon_words("albumin_trace"))}})
for _lx in LEXICONS.values():
    for _i, _names in enumerate(_lx.get("month_names", []), start=1):
        for _w in _names.split():
            _MONTHS[normalise(_w)] = _i
_NEXT_WEEK += [normalise(p) for p in lexicon_words("next_week")]
_DISFLUENCY |= _n(lexicon_words("disfluencies"))


def _alt(words) -> str:
    return "|".join(sorted({re.escape(normalise(w)) for w in words}, key=len, reverse=True))


# no \b: Python treats Indic vowel signs as non-word chars, so boundaries are spelled out
_NEG_AFTER = re.compile(rf"^\s*(\S+\s+){{0,2}}({_alt(_NEG_WORDS + lexicon_words('negation'))})(?=\s|$)")
_NEG_BEFORE = re.compile(rf"(?:^|\s)({_alt(_NEG_BEFORE_WORDS + lexicon_words('negation_before'))})\s+(\S+\s+)?$")
# Dravidian languages glue "not" onto the word: வீக்கமில்லை = வீக்கம் + இல்லை
_NEG_SUFFIX = re.compile(rf"^\S*({_alt(lexicon_words('negation_suffixes'))})(?=\s|$)") \
    if lexicon_words("negation_suffixes") else None


class Tok:
    __slots__ = ("t", "raw", "num", "used")

    def __init__(self, t, raw, num=None):
        self.t, self.raw, self.num, self.used = t, raw, num, False


def _split(text: str) -> list[str]:
    out = []
    for chunk in re.split(r"[\s,;:!?।|()\"'“”‘’]+", text):
        for piece in re.findall(r"\d+(?:\.\d+)?|/|[^\d/]+", chunk):
            piece = piece.strip(".-")
            if piece:
                out.append(piece)
    return out


def tokenize(text: str) -> list[Tok]:
    norm, raw = _split(normalise(text)), _split(text)
    if len(norm) != len(raw):  # normalisation never changes boundaries; guard anyway
        raw = norm
    toks = []
    for t, r in zip(norm, raw):
        if t in _DISFLUENCY or (toks and toks[-1].t == t):  # "um", and stutters / restart repeats: "58 58"
            continue
        num = float(t) if re.fullmatch(r"\d+(?:\.\d+)?", t) else NUM_WORDS.get(t)
        toks.append(Tok(t, r, num))
    return _merge_numbers(_merge_english(toks))


def _merge_english(toks: list[Tok]) -> list[Tok]:
    """"fifty five" -> 55, "one forty" / "one hundred forty" -> 140 (how BP is often read out)."""
    out: list[Tok] = []
    unit_at = None  # index in out of the last English unit word, for "one forty"
    i = 0
    while i < len(toks):
        t = toks[i].t
        if t in _EN_TENS or t in _EN_TEENS:
            v = _EN_TENS.get(t) or _EN_TEENS[t]
            if t in _EN_TENS and i + 1 < len(toks) and _EN_UNITS.get(toks[i + 1].t, 0) > 0:
                v, i = v + _EN_UNITS[toks[i + 1].t], i + 1
            if unit_at is not None and unit_at == len(out) - 1 and out[-1].num in (1, 2):
                v += out.pop().num * 100
            out.append(Tok(str(v), str(v), float(v)))
            unit_at = None
        elif t == "hundred" and unit_at is not None and unit_at == len(out) - 1:
            out[-1] = Tok(str(int(out[-1].num * 100)), "", out[-1].num * 100)
            if i + 1 < len(toks) and toks[i + 1].t == "and":
                i += 1
            nxt = toks[i + 1].t if i + 1 < len(toks) else ""
            if nxt in _EN_TENS or nxt in _EN_TEENS or nxt in _EN_UNITS:
                unit_at = len(out) - 1  # let the next word add on
                base = out.pop().num
                sub = _merge_english(toks[i + 1:i + 3])[0]
                i += 2 if (nxt in _EN_TENS and len(toks) > i + 2 and toks[i + 2].t in _EN_UNITS) else 1
                out.append(Tok(str(int(base + sub.num)), "", base + sub.num))
                unit_at = None
        elif t in _EN_UNITS:
            out.append(Tok(t, toks[i].raw, float(_EN_UNITS[t])))
            unit_at = len(out) - 1
        else:
            out.append(toks[i])
            unit_at = None
        i += 1
    return out


def _merge_numbers(toks: list[Tok]) -> list[Tok]:
    out: list[Tok] = []
    i = 0
    while i < len(toks):
        tk = toks[i]
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        # "साढ़े दस" -> 10.5
        if tk.t in _FRACTION_PREFIX and nxt is not None and nxt.num is not None:
            out.append(Tok(nxt.t, nxt.raw, nxt.num + _FRACTION_PREFIX[tk.t]))
            i += 2
            continue
        # "एक सौ बीस" -> 120
        if tk.t == normalise("सौ") and out and out[-1].num is not None and out[-1].num < 10:
            base = out.pop().num * 100
            if nxt is not None and nxt.num is not None and nxt.num < 100:
                base, i = base + nxt.num, i + 1
            out.append(Tok(str(int(base)), str(int(base)), base))
            i += 1
            continue
        # "दस point पांच" -> 10.5
        if tk.t in _POINT and out and out[-1].num is not None and nxt is not None and nxt.num is not None \
                and nxt.num < 10 and float(nxt.num).is_integer():
            prev = out.pop()
            val = float(f"{int(prev.num)}.{int(nxt.num)}")
            out.append(Tok(str(val), str(val), val))
            i += 2
            continue
        # self-correction "58 नहीं 56", "12.5 nahi nahi 11.5", "58 galat bola 56" -> keep the last number
        if tk.t in CORRECTION and out and out[-1].num is not None:
            j = i
            while j < len(toks) and toks[j].t in CORRECTION:
                j += 1
            if j < len(toks) and toks[j].num is not None:
                out.pop()
                i = j
                continue
        out.append(tk)
        i += 1
    return _merge_kilo_gram(out)


def _merge_kilo_gram(toks: list[Tok]) -> list[Tok]:
    """"9 किलो 400 ग्राम" -> 9.4 किलो"""
    out, i = [], 0
    while i < len(toks):
        if i + 3 < len(toks) and toks[i].num is not None and toks[i + 1].t in _KILO \
                and toks[i + 2].num is not None and toks[i + 2].num < 1000 and toks[i + 3].t in _GRAM:
            val = round(toks[i].num + toks[i + 2].num / 1000, 2)
            out += [Tok(str(val), str(val), val), toks[i + 1]]
            i += 4
            continue
        out.append(toks[i])
        i += 1
    return out


def _age_from_dob(day: int, month: int, year: int, today: date) -> int | None:
    try:
        dob = date(year, month, day)
    except ValueError:
        return None
    months = (today.year - dob.year) * 12 + today.month - dob.month - (today.day < dob.day)
    return months if 0 <= months <= 72 else None


def _next_word(toks, i, limit=2):
    j = i + 1
    while j < len(toks) and toks[j].t in FILLERS and j - i <= limit:
        j += 1
    return j if j < len(toks) else None


def _keyword_maps(fields):
    before, after, stop = {}, {}, set()
    for f in fields:
        for w in f.get("before", []):
            nw = normalise(w)
            stop.add(nw)
            if f["type"] in ("int", "float", "date"):
                before[nw] = f["key"]
        for w in f.get("after", []):
            nw = normalise(w)
            stop.add(nw)
            after[nw] = f["key"]
        for p in f.get("phrases", []):
            stop.update(normalise(p).split())
    return before, after, stop


def _clauses(transcript: str) -> list[str]:
    """Split at punctuation (not decimal points), pad with spaces so phrases can anchor on word edges."""
    parts = re.split(r"[,;:!?।|\n]|(?<!\d)\.(?!\d)", normalise(transcript))
    return [f" {' '.join(c.split())} " for c in parts if c.strip()]


@cache
def _prepared(visit_type: str):
    """Keyword maps for one register, built once per process (lexicons are fixed after import)."""
    spec = VISIT_TYPES[visit_type]["fields"]
    before, after, stop = _keyword_maps(spec)
    symptoms = sorted({normalise(p) for v in DANGER_SIGNS_ANC.values() for p in v["phrases"]}
                      | {normalise(p) for f in spec if f["type"] == "bool" for p in f["phrases"]})
    stop |= {w for p in symptoms for w in p.split()}  # "सिरदर्द है" has no name in it
    stop |= _BP_KEYS | _YEAR_UNITS | _MONTH_UNITS | set(_TD_ORDINAL) | set(_SEX) | set(NUM_WORDS) | set(_MONTHS)
    return before, after, frozenset(stop), symptoms


def _has_phrase(clauses: list[str], phrases, symptoms: list[str]) -> bool:
    """True if any phrase occurs without a nearby negation ("सूजन नहीं", "no swelling")."""
    for p in phrases:
        p = normalise(p)
        for c in clauses:
            for m in re.finditer(re.escape(p), c):
                tail = c[m.end():m.end() + 25]
                cut = min((k for s in symptoms if (k := tail.find(s)) > 0), default=len(tail))
                tail = tail[:cut]  # "not" after the NEXT symptom belongs to that symptom
                if _NEG_AFTER.search(tail) or (_NEG_SUFFIX and _NEG_SUFFIX.search(tail)) \
                        or _NEG_BEFORE.search(c[max(0, m.start() - 15):m.start()]):
                    continue
                return True
    return False


def _name_like(tok: Tok, stop: set) -> bool:
    return (tok.num is None and not any(c.isdigit() for c in tok.t) and len(tok.t) > 1
            and tok.t not in stop and tok.t not in FILLERS and tok.t not in CORRECTION and tok.t != "/")


def _backtrack(toks, j, stop):
    """After a name ending at j: "Sunita nahi Sunaina" -> (["Sunaina"], end) if a correction follows, else None."""
    k = j
    while k < len(toks) and toks[k].t in CORRECTION:
        k += 1
    if k == j:
        return None
    words = []
    while k < len(toks) and len(words) < 2 and not toks[k].used and _name_like(toks[k], stop):
        words.append(_pretty(toks[k].raw))
        k += 1
    return (words, k) if words else None


def _pretty(raw: str) -> str:
    return raw.title() if raw.isascii() else raw


def _resolve_day(day: int, month: int | None, today: date) -> str | None:
    try:
        if month:
            d = date(today.year, month, day)
            return (d if d >= today else date(today.year + 1, month, day)).isoformat()
        d = date(today.year, today.month, day)
        if d > today:
            return d.isoformat()
        y, m = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
        return date(y, m, day).isoformat()
    except ValueError:
        return None


def extract(visit_type: str, transcript: str, today: date | None = None) -> dict:
    """Returns {"fields": {...}, "unplaced": [numbers we heard but could not place]}."""
    today = today or date.today()
    spec = VISIT_TYPES[visit_type]["fields"]
    keys = {f["key"] for f in spec}
    before, after, stop, symptoms = _prepared(visit_type)
    toks = tokenize(transcript)
    norm_text = " ".join(t.t for t in toks)
    out: dict = {}

    # 1. Blood pressure: "120/80", "120 बटा 80", "बीपी 120 80"
    if "bp_systolic" in keys:
        for i, tk in enumerate(toks):
            if tk.num is None or tk.used:
                continue
            j = i + 2 if i + 2 < len(toks) and toks[i + 1].t in _BP_SEP else None
            if j is None and i + 1 < len(toks) and any(t.t in _BP_KEYS for t in toks[max(0, i - 3):i]):
                j = i + 1
            if j is not None and j < len(toks) and toks[j].num is not None:
                s, d = tk.num, toks[j].num
                if 60 <= s <= 250 and 30 <= d <= 160 and s > d:
                    out["bp_systolic"], out["bp_diastolic"] = int(s), int(d)
                    tk.used = toks[j].used = True

    # 2. Enums that consume a number: Td dose ("टीटी 2", "टीडी दूसरा", "बूस्टर")
    if "td_dose" in keys:
        td_keys = _n(next(f for f in spec if f["key"] == "td_dose")["before"])
        for i, tk in enumerate(toks):
            if _TD_ORDINAL.get(tk.t) == "Td-Booster":
                out["td_dose"] = "Td-Booster"
            if tk.t not in td_keys:
                continue
            if i > 0 and toks[i - 1].t in _TD_ORDINAL:  # "पहला टीका"
                out["td_dose"], toks[i - 1].used = _TD_ORDINAL[toks[i - 1].t], True
                continue
            for nx in toks[i + 1:i + 4]:
                if nx.num in (1.0, 2.0) and not nx.used:
                    out["td_dose"], nx.used = ("Td1", "Td2")[int(nx.num) - 1], True
                    break
                if nx.t in _TD_ORDINAL:
                    out["td_dose"], nx.used = _TD_ORDINAL[nx.t], True
                    break
    if "urine_albumin" in keys:
        alb_keys = _n(next(f for f in spec if f["key"] == "urine_albumin")["before"])
        for i, tk in enumerate(toks):
            if tk.t not in alb_keys:
                continue
            for nx in toks[i + 1:i + 5]:
                if nx.num in (1.0, 2.0, 3.0, 4.0) and not nx.used:
                    out["urine_albumin"], nx.used = f"{int(nx.num)}+", True
                    break
                if nx.t in _ALB_WORDS:
                    out["urine_albumin"] = _ALB_WORDS[nx.t]
                    break
    if "sex" in keys:
        for tk in toks:
            if tk.t in _SEX:
                out["sex"] = _SEX[tk.t]

    # 3. Child age: "2 साल 3 महीने", "डेढ़ साल", "8 महीने का"
    if "age_months" in keys:
        months = None
        for i, tk in enumerate(toks):
            j = _next_word(toks, i, limit=0) if tk.num is not None and not tk.used else None
            if j is not None and toks[j].t in _YEAR_UNITS | _MONTH_UNITS:
                months = (months or 0) + tk.num * (12 if toks[j].t in _YEAR_UNITS else 1)
                tk.used = True
        if months is not None:
            out["age_months"] = int(round(months))

    # 4. Next visit: "15 तारीख", "15 दिसंबर", "10 दिन बाद", "अगले हफ्ते"
    if "next_visit" in keys:
        for i, tk in enumerate(toks):
            if tk.num is None or tk.used:
                continue
            j = _next_word(toks, i, limit=0)
            if j is not None and j + 1 < len(toks) and len(toks[j].t) <= 2 and toks[j + 1].t in _MONTHS:
                j += 1  # day suffix: "15th December", "১০ই জানুয়ারি"
            birth = any(t.t in _BIRTH for t in toks[max(0, i - 2):i])
            if j is not None and toks[j].t in _MONTHS and 1 <= tk.num <= 31 and birth:
                # "जन्म 10 जनवरी 2025" is a date of birth, not the next visit
                tk.used = True
                yr = toks[j + 1] if j + 1 < len(toks) and toks[j + 1].num and 2000 <= toks[j + 1].num <= 2100 else None
                if yr is not None:
                    yr.used = True
                    if "age_months" in keys:
                        age = _age_from_dob(int(tk.num), _MONTHS[toks[j].t], int(yr.num), today)
                        if age is not None:
                            out.setdefault("age_months", age)
            elif j is not None and toks[j].t in _MONTHS and 1 <= tk.num <= 31:
                out["next_visit"], tk.used = _resolve_day(int(tk.num), _MONTHS[toks[j].t], today), True
            elif j is not None and 1 <= tk.num <= 366 and (toks[j].t in _DAYS_LATER or toks[j].t in _DAY_WORDS and (
                    (j + 1 < len(toks) and toks[j + 1].t in _LATER) or (i > 0 and toks[i - 1].t in _LATER_BEFORE))):
                out["next_visit"], tk.used = (today + timedelta(days=int(tk.num))).isoformat(), True
        # month first: "December 15", "జనవరి 5న", "ജനുവരി 5-ന്"
        units = set(after) | _KILO | _YEAR_UNITS | _MONTH_UNITS | _DAY_WORDS
        for i, tk in enumerate(toks[:-1]):
            nx = toks[i + 1]
            unit_after = i + 2 < len(toks) and toks[i + 2].t in units
            if tk.t in _MONTHS and nx.num is not None and not nx.used and 1 <= nx.num <= 31 and float(nx.num).is_integer() \
                    and not unit_after and not any(t.t in _BIRTH for t in toks[max(0, i - 2):i]):
                out["next_visit"], nx.used = _resolve_day(int(nx.num), _MONTHS[tk.t], today), True
        if any(p in norm_text for p in _NEXT_WEEK):
            out.setdefault("next_visit", (today + timedelta(days=7)).isoformat())

    # 5. Every remaining number -> one field, by unit after or keyword before
    unplaced = []
    for i, tk in enumerate(toks):
        if tk.num is None or tk.used:
            continue
        field = None
        for k in range(i - 1, max(-1, i - 5), -1):  # keyword before, stop at another number
            if toks[k].num is not None:
                break
            if toks[k].t in before:
                f = before[toks[k].t]
                p = k - 1
                while p >= 0 and toks[p].t in FILLERS | _POSSESSIVE:
                    p -= 1
                # "17 বছর বয়স, 8 মাস" / "17 வயசு, 8": that age word closes the previous number, it doesn't open this one
                if p >= 0 and (after.get(toks[p].t) == f or (toks[p].num is not None and after.get(toks[k].t) == f)):
                    break
                field = f
                break
        if field is None:
            j = _next_word(toks, i)
            if j is not None and toks[j].t in after:
                field = after[toks[j].t]
        if field is None:  # last resort: a keyword just after the number ("30 iron ki goli")
            for k in range(i + 1, min(len(toks), i + 4)):
                if toks[k].num is not None:
                    break
                if toks[k].t in before or toks[k].t in after:
                    field = before.get(toks[k].t) or after[toks[k].t]
                    break
            if field == "next_visit":  # "రెండు కాళ్ళు ... next week": a count is not a visit day
                field = None
        if field is None:
            unplaced.append(tk.num)
            continue
        tk.used = True
        if field == "next_visit":
            if 1 <= tk.num <= 31:
                out["next_visit"] = _resolve_day(int(tk.num), None, today)
        else:
            out[field] = tk.num  # later mention wins: "वजन 58 ... वजन 56"

    # 6. Text fields: after their keyword ("पति रमेश", "नाम सुनीता"), else leading words for name
    if "mother_name" in keys:  # "सुनीता की बेटी", "Sunita ka beta" -> mother
        for k in range(1, len(toks) - 1):
            if toks[k].t in _POSSESSIVE and toks[k + 1].t in _CHILD_WORDS and _name_like(toks[k - 1], stop):
                start = k - 2 if k >= 2 and _name_like(toks[k - 2], stop) and not toks[k - 2].used else k - 1
                out["mother_name"] = " ".join(_pretty(t.raw) for t in toks[start:k])
                for t in toks[start:k + 2]:
                    t.used = True
                break
    # "name" goes last so "पति का नाम रमेश" is claimed by husband_name, not by the generic "नाम" cue
    for f in sorted((f for f in spec if f["type"] == "text"), key=lambda f: f["key"] == "name"):
        cues = _n(f.get("before", []))
        for i, tk in enumerate(toks):
            if tk.t not in cues or tk.used:
                continue
            j, possessive, naam = i + 1, False, False
            while j < len(toks) and toks[j].t in FILLERS | _NAAM:
                possessive |= toks[j].t in _POSSESSIVE
                naam |= toks[j].t in _NAAM
                j += 1
            if possessive and not naam:  # "माँ का दूध" is not a name; "माँ का नाम पूजा" is
                continue
            words = []
            while j < len(toks) and len(words) < 2 and not toks[j].used and _name_like(toks[j], stop):
                words.append(_pretty(toks[j].raw))
                j += 1
            if words:
                fixed = _backtrack(toks, j, stop)
                if fixed:
                    words, j = fixed
                out[f["key"]] = " ".join(words)
                for t in toks[i:j]:
                    t.used = True
                break
    if "name" not in out:
        words = []
        lead = 0
        while lead < len(toks) and toks[lead].t in FILLERS:  # "आज अर्जुन को..."
            lead += 1
        first = _clauses(transcript)[:1]  # "ബിന്ദു, കമ്പനിയിൽ...": the name ends at the comma
        limit = max(1, len(first[0].split()) - lead) if first and len(_clauses(transcript)) > 1 else 2
        end = lead
        for tk in toks[lead:lead + min(2, limit)]:
            if tk.used or not _name_like(tk, stop):
                break
            words.append(_pretty(tk.raw))
            end += 1
        fixed = _backtrack(toks, end, stop) if words else None
        if fixed:
            words = fixed[0]
        if words:
            out["name"] = " ".join(words)

    # 7. Phrase-based fields
    clauses = _clauses(transcript)
    if "danger_signs" in keys:
        out["danger_signs"] = [k for k, v in DANGER_SIGNS_ANC.items() if _has_phrase(clauses, v["phrases"], symptoms)]
        if not out["danger_signs"]:
            del out["danger_signs"]
    for f in spec:
        if f["type"] == "bool" and _has_phrase(clauses, f["phrases"], symptoms):
            out[f["key"]] = True

    return {"fields": {k: v for k, v in out.items() if v is not None}, "unplaced": unplaced}


def bare_number(transcript: str) -> float | None:
    """The one number in a short answer: "साढ़े छह" right after the app asked for Hb."""
    nums = [t.num for t in tokenize(transcript) if t.num is not None]
    return nums[0] if len(nums) == 1 else None
