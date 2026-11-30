# Portions of this file are adapted from Google's Khmer text-normalization
# grammars (https://github.com/google/language-resources, km/textnorm/),
# Copyright 2018 Google LLC, licensed under the Apache License, Version 2.0
# (see khmer_nlp_toolkits/verbalize/lexicon/LICENSE-APACHE-2.0 and .../lexicon/NOTICE).
# Modified (khmer_tn, now khmer_nlp_toolkits.verbalize): the Thrax/FST rules and word lists were converted
# to Python dicts; lines marked "khmer_tn:" are our additions or changes.
"""Khmer word lists adapted from Google's Khmer TN grammars (Apache-2.0).

Source: github.com/google/language-resources, km/textnorm/ (see NOTICE).
Each table names the Google file it comes from. Lines marked "khmer_tn:"
are our additions or spelling alignments, not Google's.

Khmer compounds are written without the internal spaces Google's FST output
uses ("ដុល្លារ អូស្រ្តាលី" -> "ដុល្លារអូស្ត្រាលី"), to match khmer_tn's
concatenated output style.
"""

# ---------------------------------------------------------------- dates ---
# classifier/date.grm, verbalizer/date.grm
MONTH_NAMES = ["មករា", "កុម្ភៈ", "មីនា", "មេសា", "ឧសភា", "មិថុនា",
               "កក្កដា", "សីហា", "កញ្ញា", "តុលា", "វិច្ឆិកា", "ធ្នូ"]

# written form -> month number. Google spells March "មិនា" (a typo of
# "មីនា"); we accept both in input and always output "មីនា".
MONTH_INPUT = {name: i + 1 for i, name in enumerate(MONTH_NAMES)}
MONTH_INPUT.update({
    "មិនា": 3,                        # Google's spelling
    "កុម្ភះ": 2,                      # khmer_tn: common typo (ះ for ៈ)
})
# khmer_tn: English month names, frequent in mixed Khmer/English text
_EN_MONTHS = ["january", "february", "march", "april", "may", "june", "july",
              "august", "september", "october", "november", "december"]
MONTH_INPUT_EN = {m: i + 1 for i, m in enumerate(_EN_MONTHS)}
MONTH_INPUT_EN.update({m[:3]: i + 1 for i, m in enumerate(_EN_MONTHS)})
MONTH_INPUT_EN["sept"] = 9

# classifier/date.grm `weekdays` (abbreviations need the trailing dot)
WEEKDAYS = ["ចន្ទ", "អង្គារ", "ពុធ", "ព្រហស្បតិ៍", "សុក្រ", "សៅរ៍", "អាទិត្យ"]
WEEKDAY_ABBR = {"ច": "ចន្ទ", "អ": "អង្គារ", "ពុ": "ពុធ", "ព្រ": "ព្រហស្បតិ៍",
                "សុ": "សុក្រ", "ស": "សៅរ៍", "អា": "អាទិត្យ"}
WEEKDAY_INPUT = {w: w for w in WEEKDAYS}
WEEKDAY_INPUT["ច័ន្ទ"] = "ច័ន្ទ"      # khmer_tn: the more common spelling of Monday

# ---------------------------------------------------------------- money ---
# verbalizer/money_major.txt + money_minor.txt: code -> (major, minor|None)
CURRENCIES = {
    # khmer_tn: Google says "ដុល្លារ អាមេរិក"; use style="google" for that
    "usd": ("ដុល្លារ", "សេន"),
    # khmer_tn: riel decimals read as ក្បៀស, like the core MONEY rule
    "khr": ("រៀល", None),
    "eur": ("អឺរ៉ូ", "សេន"),
    "gbp": ("ផោន", "ផិននី"),
    "jpy": ("យ៉េន", None),
    "cny": ("យ៉ន់", "សេន"),
    "thb": ("បាត", "សាតាំង"),
    "vnd": ("ដុង", None),
    "krw": ("វ៉ុន", None),
    "lak": ("គីប", "អាត"),
    "mmk": ("ក្យាត", None),
    "myr": ("រីងហ្គីតម៉ាឡេស៊ី", "សេន"),
    "php": ("ប៉េសូហ្វីលីពីន", "សេនតាវ៉ូ"),
    "idr": ("រូពីឥណ្ឌូនេស៊ី", None),
    "inr": ("រូពីឥណ្ឌា", "ប៉ៃសា"),
    "aud": ("ដុល្លារអូស្ត្រាលី", "សេន"),
    "cad": ("ដុល្លារកាណាដា", "សេន"),
    "chf": ("ហ្វ្រង់ស្វីស", "រ៉ាផិន"),
    "sgd": ("ដុល្លារសិង្ហបុរី", "សេន"),   # khmer_tn: not in Google's list
}
USD_GOOGLE = "ដុល្លារអាមេរិក"

# classifier/money.grm `currency_names` + NORM_CURRENCY_SYMBOLS (+ khmer_tn extras)
CURRENCY_FORMS = {
    "$": "usd", "US$": "usd", "USD": "usd", "dollar": "usd", "dollars": "usd",
    "ដុល្លារ": "usd", "ដុល្លារអាមេរិក": "usd",
    "៛": "khr", "KHR": "khr", "riel": "khr", "riels": "khr", "រៀល": "khr",
    "€": "eur", "EUR": "eur", "euro": "eur", "euros": "eur", "អឺរ៉ូ": "eur",
    "£": "gbp", "GBP": "gbp", "pound": "gbp", "pounds": "gbp",
    "¥": "jpy", "JPY": "jpy", "yen": "jpy", "យ៉េន": "jpy",
    "CNY": "cny", "RMB": "cny", "yuan": "cny", "យ៉ន់": "cny", "យ័ន": "cny",
    "฿": "thb", "THB": "thb", "baht": "thb", "បាត": "thb",
    "₫": "vnd", "VND": "vnd", "dong": "vnd", "ដុង": "vnd",
    "₩": "krw", "KRW": "krw", "won": "krw", "វ៉ុន": "krw",
    "₭": "lak", "LAK": "lak", "kip": "lak", "គីប": "lak",
    "MMK": "mmk", "kyat": "mmk",
    "RM": "myr", "MYR": "myr", "ringgit": "myr",
    "₱": "php", "PHP": "php", "peso": "php", "pesos": "php",
    "Rp": "idr", "IDR": "idr", "rupiah": "idr",
    "₹": "inr", "INR": "inr", "rupee": "inr", "rupees": "inr",
    "A$": "aud", "AUD": "aud", "C$": "cad", "CAD": "cad",
    "CHF": "chf", "S$": "sgd", "SGD": "sgd",
}
# Khmer-script currency words: when one of these FOLLOWS a number the core
# MONEY rule (ដុល្លារ, រៀល) or plain CARDINAL already reads the text right.
KHMER_CURRENCY_WORDS = [f for f in CURRENCY_FORMS
                        if "\u1780" <= f[0] <= "\u17ff" and len(f) > 1]

# classifier/money.grm + verbalizer/money.grm `quantities`
MONEY_SCALES = {
    "លាន": "លាន", "កោដិ": "កោដិ", "ប៊ីលាន": "ប៊ីលាន", "ទ្រីលាន": "ទ្រីលាន",
    "ពាន់លាន": "ពាន់លាន",            # khmer_tn: the usual way to say "billion"
    # khmer_tn: English scale words in web text
    "million": "លាន", "billion": "ពាន់លាន", "M": "លាន", "B": "ពាន់លាន",
    "bn": "ពាន់លាន", "K": "ពាន់", "k": "ពាន់",
}

# -------------------------------------------------------------- measure ---
# verbalizer/measure_prefixes_en.txt (symbol form) and measure_units_en.txt
MILLI = "មិល្លី"   # khmer_tn: Google writes "មីល្លី"; core khmer_tn uses "មិល្លី"
SI_PREFIX = {
    "P": "ពែតា", "T": "តេរ៉ា", "G": "ជីហ្គា", "M": "មេហ្គា", "k": "គីឡូ",
    "K": "គីឡូ", "h": "ហិកតូ", "da": "ដេកា", "d": "ដេស៊ី", "c": "សង់ទី",
    "m": MILLI, "µ": "ម៉ៃក្រូ", "μ": "ម៉ៃក្រូ", "u": "ម៉ៃក្រូ", "n": "ណាណូ",
    "p": "ពីកូ",
}
# base symbol -> (Khmer name, prefixes that combine with it)
SI_BASE = {
    "m": ("ម៉ែត្រ", "kcmµμund"),
    "g": ("ក្រាម", "kmµμu"),
    "l": ("លីត្រ", "mcdk"),  "L": ("លីត្រ", "mcdk"),
    "s": ("វិនាទី", "mµμun"),
    "Hz": ("អ៊ែក្ស", "kMGT"),
    "W": ("វ៉ាត់", "kMGTm"),
    "Wh": ("វ៉ាត់ម៉ោង", "kMGT"),
    "V": ("វ៉ុល", "kMm"),
    "A": ("អំពែរ", "km"),
    "Pa": ("ប៉ាស្កាល់", "hkMG"),
    "J": ("ស៊ូល", "kMG"),
    "N": ("ញ៉ូតុន", "k"),
    "Ω": ("អូម", "kM"),
    "B": ("បៃ", "kKMGTP"),
    "b": ("ប៊ីត", "kKMGT"),
    "bps": ("ប៊ីតក្នុងមួយវិនាទី", "kKMGT"),
    "cal": ("កាឡូរី", "k"),
    "dB": ("ដេស៊ីប៊ែល", ""),
    "mol": ("ម៉ូល", "m"),
}
# bare base symbols that are too ambiguous to read without a prefix
SI_NO_BARE = {"A", "B", "b", "N", "J", "s", "l"}

# verbalizer/measure_units_en.txt (imperial and misc, written abbreviations)
ENGLISH_UNITS = {
    "ft": "ហ្វ៊ូត", "feet": "ហ្វ៊ូត", "foot": "ហ្វ៊ូត",
    "inch": "អ៊ីញ", "inches": "អ៊ីញ",
    "yd": "យ៉ាត", "mi": "ម៉ាយល៍", "mile": "ម៉ាយល៍", "miles": "ម៉ាយល៍",
    "mph": "ម៉ាយល៍ក្នុងមួយម៉ោង",
    "lb": "ផោន", "lbs": "ផោន", "oz": "អោនស៍", "gal": "ហ្គាឡុង",
    "kph": "គីឡូម៉ែត្រក្នុងមួយម៉ោង", "kmh": "គីឡូម៉ែត្រក្នុងមួយម៉ោង",
    "px": "ភិកស៊ែល", "kcal": "គីឡូកាឡូរី",
}

# classifier/measure_units_abbv.txt: Khmer abbreviations.
# key = letters (tuple), value = (expansion, can_be_written_without_dots)
# khmer_tn: one-letter and word-like abbreviations (ក, ម, ល, ដក = "minus" ...)
# are only accepted WITH dots (e.g. "ក." "ដ.ក."), to avoid misreading words.
KHMER_ABBR_UNITS = {
    ("ក",): ("ក្រាម", False),
    ("ដ", "ក"): ("ដេស៊ីក្រាម", False),
    ("ស", "ក"): ("សង់ទីក្រាម", False),
    ("គ", "ក"): ("គីឡូក្រាម", True),
    ("គ", "ក្រ"): ("គីឡូក្រាម", True),
    ("ម៉",): ("ម៉ោង", False),
    ("ល",): ("លីត្រ", False),
    ("ម", "ល"): (MILLI + "លីត្រ", True),
    ("ស", "ល"): ("សង់ទីលីត្រ", False),
    ("ដ", "ល"): ("ដេស៊ីលីត្រ", False),
    ("គ", "ល"): ("គីឡូលីត្រ", False),
    ("ម",): ("ម៉ែត្រ", False),
    ("ម", "ម"): (MILLI + "ម៉ែត្រ", True),
    ("ស", "ម"): ("សង់ទីម៉ែត្រ", True),
    ("ដ", "ម"): ("ដេស៊ីម៉ែត្រ", False),
    ("គ", "ម"): ("គីឡូម៉ែត្រ", True),
}

# classifier/measure_units_km.txt (unit words already written in Khmer).
# Matching these only marks the span as MEASURE; the text is unchanged.
KHMER_UNIT_WORDS = [
    "ម៉ែត្រ", "គីឡូម៉ែត្រ", "សង់ទីម៉ែត្រ", "មីលីម៉ែត្រ", "មិល្លីម៉ែត្រ",
    "ម៉ែត្រការ៉េ", "ម៉ែត្រគូប", "គីឡូក្រាម", "ក្រាម", "មីលីក្រាម",
    "មិល្លីក្រាម", "លីត្រ", "មីលីលីត្រ", "មិល្លីលីត្រ", "តោន", "ហិកតា",
    "ហិកតារ", "អង្សាសេ", "ដឺក្រេ", "វ៉ាត់", "គីឡូវ៉ាត់", "វ៉ុល", "អំពែរ",
    "ម៉ាយល៍", "អ៊ីញ", "ហ្វ៊ូត", "យ៉ាត", "កាឡូរី", "ប៊ីត", "បៃ", "គីឡូ",
]
# time units among measure_units_km.txt -> DURATION
KHMER_TIME_UNIT_WORDS = [
    "វិនាទី", "នាទី", "ម៉ោង", "ថ្ងៃ", "សប្ដាហ៍", "សប្តាហ៍", "អាទិត្យ", "ខែ",
    "ឆ្នាំ", "ទសវត្សរ៍", "សតវត្សរ៍", "សហស្សវត្សរ៍",
]

SQUARE = "ការ៉េ"   # khmer_tn: Google writes "ការេ"; core khmer_tn uses "ការ៉េ"
CUBIC = "គូប"
PER = "ក្នុងមួយ"    # measure.grm `pers`

# ------------------------------------------------------------ connector ---
# verbalizer/connector.grm
RANGE_WORD_GOOGLE = "ទៅ"
RATIO_WORD = "ទល់"
BY_WORD = "គុណនឹង"

# ---------------------------------------------------------------- time ---
# verbalizer/time.grm
MIDNIGHT = "អធ្រាត្រ"

# -------------------------------------------------------------- symbols ---
# verbalizer/verbatim.tsv (subset that is safe to speak)
MATH_SYMBOLS = {
    "+": "បូក", "−": "ដក", "×": "គុណនឹង", "÷": "ចែកនឹង", "=": "ស្មើ",
    "<": "តូចជាង", ">": "ធំជាង", "*": "គុណនឹង",
    "≤": "តូចជាងឬស្មើ", "≥": "ធំជាងឬស្មើ", "≠": "មិនស្មើ",   # khmer_tn
}
PREFIX_SYMBOLS = {
    "±": "បូកឬដក", "~": "ប្រហែល",
    "≈": "ប្រហែល",                                           # khmer_tn
    "√": "ឫសការ៉េនៃ",
}
SYMBOLS = {
    "&": "និង", "©": "កម្មសិទ្ធិបញ្ញា", "™": "ធី អឹម", "®": "អា",
    "∞": "អនន្ត", "♯": "សាប", "♭": "ហ្វ្ល៊ែត",
}
GREEK = {
    "Α": "អាល់ហ្វា", "Β": "បែតា", "Γ": "ហ្គាម៉ា", "Δ": "ដែលតា", "Ε": "អ៊ែបស៊ីឡុន",
    "Ζ": "ហ្ស៊ែតា", "Η": "អេតា", "Θ": "តែតតា", "Ι": "អាយអូតា", "Κ": "កាបប៉ា",
    "Λ": "ឡាំដា", "Μ": "មុយ", "Ν": "នុយ", "Ξ": "ស៊ី", "Ο": "អូម៉ៃក្រុន",
    "Π": "ផាយ", "Ρ": "រ៉ូ", "Σ": "ស៊ិចម៉ា", "Τ": "តៅ", "Υ": "អាប់ស៊ីឡុន",
    "Φ": "ហ្វ៊ី", "Χ": "ឈី", "Ψ": "ស៊ី", "Ω": "អូមេហ្គា",
    "α": "អាល់ហ្វា", "β": "បេតា", "γ": "ហ្គាម៉ា", "δ": "ដែលតា", "ε": "អ៊ែបស៊ីឡុន",
    "ζ": "ហ្ស៊ែតា", "η": "អេតា", "θ": "តែតតា", "ι": "អាយអូតា", "κ": "កាបប៉ា",
    "λ": "ឡាំដា", "μ": "មុយ", "ν": "នុយ", "ξ": "ស៊ី", "ο": "អូម៉ៃក្រុន",
    "π": "ផាយ", "ρ": "រ៉ូ", "σ": "ស៊ិចម៉ា", "ς": "ស៊ិចម៉ា", "τ": "តៅ",
    "υ": "អាប់ស៊ីឡុន", "φ": "ហ្វ៊ី", "ϕ": "ហ្វ៊ី", "χ": "ឈី", "ψ": "ស៊ី",
    "ω": "អូមេហ្គា",
}

# verbalizer/electronic.grm
URL_DOT = "ចុច"            # khmer_tn: matches EMAIL; Google says "ដត់"
URL_DOT_GOOGLE = "ដត់"
URL_SLASH = "ស្លាស"
URL_COLON = "ចុចពីរ"
URL_HYPHEN = "ដាច់"         # khmer_tn: Google's verbatim reads "-" as "ត្រេ"
URL_UNDERSCORE = "អាន់ឌើស្ករ"
HASH_WORD = "ទ្រុងជ្រូក"    # the "#" sign
WWW = "ដាប់ប៊ែលយូ ដាប់ប៊ែលយូ ដាប់ប៊ែលយូ"
# words read as words instead of letter by letter.
# khmer_tn: transliterations below are ours and should be checked by a native
# speaker; Google's urls.txt only lists the words, without pronunciations.
URL_WORDS = {
    "com": "ខម", "google": "ហ្គូហ្គល", "facebook": "ហ្វេសប៊ុក",
    "youtube": "យូធូប", "gmail": "ជីមែល", "telegram": "តេឡេក្រាម",
    "tiktok": "ធីកតុក", "sabay": "សប្បាយ", "khmer": "ខ្មែរ",
}

# verbalizer/emoticons.tsv
EMOTICONS = {
    ":-)": "មុខញញឹម", ":)": "មុខញញឹម", "=)": "មុខញញឹម", ":o)": "មុខញញឹម",
    ":-(": "មុខក្រៀម", ":(": "មុខក្រៀម", ":'-(": "មុខយំ", ":'(": "មុខយំ",
    ":'-)": "មុខយំសើច", ":')": "មុខយំសើច", ";-)": "មុខមិចភ្នែក",
    ";)": "មុខមិចភ្នែក", ":-P": "មុខញញឹមលៀនអណ្ដាត", ":P": "មុខញញឹមលៀនអណ្ដាត",
    "O:-)": "មុខទេពអប្សរញញឹម", "o_O": "មុខរង្វេង", "O_o": "មុខរង្វេង",
    ":-D": "មុខសើច", ":D": "មុខសើច", ":-O": "មុខរន្ធត់", ":-o": "មុខរន្ធត់",
    ">:)": "មុខអាក្រក់", ">:-)": "មុខអាក្រក់", ":-@": "មុខខឹង", ":@": "មុខខឹង",
    ":-|": "មុខស្មើ", "(>_<)": "មុខខឹង", "☹": "មុខក្រមូវ", "☺": "មុខញញឹម",
    "☻": "មុខញញឹម", "<3": "បេះដូង",      # khmer_tn: "<3"
}

# classifier/lseq_whitelist.tsv: Khmer letter-sequence abbreviations
# (written without dots) that are read letter by letter.
ACRONYM_WHITELIST = [
    "កកស", "កញ", "កមផ", "កមល", "កអក", "ខចរ", "គក", "គក្រ", "គជប", "គជអប",
    "គស", "គសក", "គសគ", "គសជ", "គសប", "ចរក", "ឆ", "ឆឡ", "តច", "តរ", "តល",
    "ទទក", "បកត", "បភវ", "បវស", "បស", "បសស", "ប្រភវ", "ប្រហរណ", "មជព", "មទ",
    "មសក", "យកន", "យង", "រខម", "រដម", "រវច", "រហទ", "សគ", "សសស", "សហន",
    "សអសក", "ហឋ", "ហវ", "ហស", "ហសន", "អកត", "អខយគម", "អគ", "អគអ", "អឃ",
    "អនក្រ", "អនក្របក", "អពក", "អវ", "អសប", "អសហ",
]
# khmer_tn: Latin acronyms that are pronounced as words, not spelled
ACRONYM_AS_WORD = {
    "ASEAN": "អាស៊ាន", "UNESCO": "យូណេស្កូ", "NASA": "ណាសា", "COVID": "កូវីដ",
    "UNICEF": "យូនីសេហ្វ", "NATO": "ណាតូ", "OK": "អូខេ",
}
