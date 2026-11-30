# Speech lexicons

The keyless parser (`app/parser.py`) understands Hindi, Hinglish and English out of the box; those words live
in `app/schemas.py` and `app/parser.py`. Each other language adds its words here as `<lang>.json`, where
`<lang>` is the same code as `static/i18n/<lang>.json`. All files are merged at start-up, so a speaker can mix
their language with English loanwords ("BP", "weight", "kg") and both are understood.

Write words the way Chrome's speech recognition prints them for that language: native script, plus the
English loanwords health workers actually say (BP, Hb, MUAC, kilo), in native script as well. List common
inflected forms as separate entries ("மாதம்", "மாதங்கள்", "மாசம்"). Matching is on whole words, except
`phrases`, which match anywhere in the text, so a stem works there.

Every key is optional. Unknown keys are ignored.

| Key | What it holds | Example (Tamil) |
|---|---|---|
| `numbers` | Number words and ordinals to value. Speech usually gives digits, so 0–20, tens, 100, half, and ordinals 1–10 are enough. Leave out a word that also means something else. | `{"ஏழு": 7, "ஏழாவது": 7}` |
| `negation` | "Not / no / absent", said after the symptom. Also read as a self-correction: "58 இல்லை 56" keeps 56. | `["இல்லை", "இல்ல"]` |
| `negation_before` | "No / without", said before the symptom. | `[]` |
| `negation_suffixes` | The tail that "not" leaves when glued onto a word (வீக்கமில்லை). | `["ில்லை"]` |
| `disfluencies` | Thinking sounds to drop (um, अं). They are removed before parsing. | `["ம்ம்"]` |
| `correction` | Extra self-correction words: "sorry", "I mean", "wrong". | `["மன்னிக்கவும்"]` |
| `fillers` | Small words to skip when reading names: is, and, of, given, today, now. | `["மற்றும்", "இன்று"]` |
| `possessive` | Stand-alone "of" words like Hindi का/की. Most languages: empty. | `[]` |
| `units.years` / `units.months` / `units.days` | Time units after a number. | `["வயது", "வருடம்"]` |
| `units.later` | "Later / after", after "N days". | `["கழித்து", "பிறகு"]` |
| `units.days_later` | One word that means "days later" (Marathi दिवसांनी). | `[]` |
| `units.kg` / `units.gram` / `units.cm` | Measure units. | `["கிலோ"]` |
| `units.tablets` | "Tablets", after a count. | `["மாத்திரை"]` |
| `units.point` | Decimal "point". | `["புள்ளி"]` |
| `units.date` | "Date", after a day number. | `["தேதி"]` |
| `bp_sep` | Word between the two BP numbers, like "by" (120 by 80). `/`, by, बटा are built in. | `["பை"]` |
| `fractions` | "And a half" words before a number, to the amount they add (साडे नऊ = 9.5). | Marathi: `{"साडे": 0.5, "सव्वा": 0.25, "पावणे": -0.25}` |
| `boy` / `girl` | Words that give the child's sex. | `["ஆண்", "பையன்"]` |
| `first` / `second` / `booster` | Td dose words. | `["முதல்"]` |
| `albumin_nil` / `albumin_trace` | Urine albumin results in words. | `["இல்லை"]` |
| `birth` | "Born / date of birth". | `["பிறந்த"]` |
| `next_week` | Whole phrases meaning "next week". | `["அடுத்த வாரம்"]` |
| `month_names` | 12 strings, January to December, variants separated by spaces. | `["ஜனவரி", ...]` |
| `keywords.<field>` | Words said before a value. Fields: `name`, `husband_name`, `mother_name`, `child` (child/baby), `age`, `months_pregnant`, `weight`, `bp`, `bp_upper`, `bp_lower`, `hb`, `albumin`, `td`, `ifa`, `calcium`, `next_visit`, `height`, `muac`. | `"weight": ["எடை"]` |
| `phrases.<sign>` | Symptom phrases. Signs: `bleeding`, `swelling`, `headache`, `blurred_vision`, `fever`, `convulsions`, `reduced_movement` (pregnancy); `oedema`, `thr_given` (child). Matched inside each comma-separated clause, which is padded with spaces: write `" ताप "` to match only the whole word. | `"fever": ["காய்ச்சல்"]` |

Test sentences for each language are in `tests/lang_cases/<lang>.json`. Every example sentence shown in the
app (`samples.*` in `static/i18n/<lang>.json`) must have a case there. Run `pytest tests/test_languages.py`.
