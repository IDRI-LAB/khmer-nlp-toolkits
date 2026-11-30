"""Rule registry: every rule, its priority, and how users pick rules.

Presets
-------
  "core"     the original 15 khmer_tn categories, output byte-identical to 0.1
  "default"  core + every extension marked default=True       (KhmerNormalizer())
  "all"      everything, including opt-in rules (acronym, emoticon, symbols, …)
  "google"   core + every rule ported from Google's grammars (source="google")

Pick rules
----------
  KhmerNormalizer(rules="core")
  KhmerNormalizer(enable=["acronym", "emoticon"], disable=["url"])
  KhmerNormalizer(rules=["date", "date_text", "money", "money_ext", "cardinal"])
  KhmerNormalizer(options={"telephone": {"grouping": "groups"}})
  KhmerNormalizer(style="google")      # Google's reading conventions
  print(rules_table())                 # list everything
"""

from dataclasses import dataclass

from .categories import (
    EmailNormalizer, TelephoneNormalizer, DateNormalizer, TimeNormalizer,
    DurationNormalizer, MoneyNormalizer, PercentNormalizer, MeasureNormalizer,
    FractionNormalizer, RangeNormalizer, DecimalNormalizer, OrdinalNormalizer,
    YearNormalizer, IdNormalizer, CardinalNormalizer,
)
from .extensions import (
    UrlNormalizer, HashtagNormalizer, DotThousandsNormalizer, DateTextNormalizer,
    RangeUnitNormalizer, VersionNormalizer, TimeExtNormalizer, RatioNormalizer,
    DimensionNormalizer, DurationExtNormalizer, MoneyExtNormalizer,
    MeasureExtNormalizer, YearSpanNormalizer, MinusSignNormalizer,
    RomanNormalizer, AddressNormalizer, MathSymbolNormalizer, SymbolNormalizer,
    AcronymNormalizer, EmoticonNormalizer, DigitsNormalizer,
)
from .lexicon import google_km as L


@dataclass(frozen=True)
class Rule:
    """One registry entry: a rule, its priority class and its preset membership."""

    name: str
    factory: type
    category: str
    source: str        # "khmer_tn" (core) or "google" / "khmer_tn" (extension)
    default: bool
    core: bool
    description: str


def _core(name, cls, desc):
    return Rule(name, cls, cls.category, "khmer_tn", True, True, desc)


def _ext(cls):
    return Rule(cls.name, cls, cls.category, cls.source, cls.default, False, cls.description)


# Priority order: earlier rules win overlapping spans.
# The core rules keep their original relative order.
REGISTRY = [
    _core("email", EmailNormalizer, "e-mail addresses, spelled"),
    _ext(UrlNormalizer),
    _ext(HashtagNormalizer),
    _core("telephone", TelephoneNormalizer, "Cambodian phone numbers, digit by digit"),
    _ext(DotThousandsNormalizer),
    _ext(RangeUnitNormalizer),
    _ext(MoneyExtNormalizer),
    _ext(DateTextNormalizer),
    _core("date", DateNormalizer, "15/07/2026, 2026-07-15, ខែ 7"),
    _ext(VersionNormalizer),
    _ext(TimeExtNormalizer),
    _ext(RatioNormalizer),
    _core("time", TimeNormalizer, "9:30, ម៉ោង 13:15:20"),
    _ext(DimensionNormalizer),
    _ext(DurationExtNormalizer),
    _core("duration", DurationNormalizer, "5 mins, 2 hrs"),
    _core("money", MoneyNormalizer, "$25.50, 5000៛, USD, riels"),
    _core("percent", PercentNormalizer, "50%, 2.5‰"),
    _ext(MeasureExtNormalizer),
    _core("measure", MeasureNormalizer, "10km, 5 kg, 30°C"),
    _core("fraction", FractionNormalizer, "3/4, 2 1/2"),
    _core("range", RangeNormalizer, "2020-2026"),
    _ext(YearSpanNormalizer),
    _ext(MinusSignNormalizer),
    _core("decimal", DecimalNormalizer, "3.14"),
    _ext(RomanNormalizer),
    _core("ordinal", OrdinalNormalizer, "ទី3"),
    _core("year", YearNormalizer, "ព.ស. / គ.ស. era abbreviations"),
    _ext(AddressNormalizer),
    _ext(MathSymbolNormalizer),
    _ext(SymbolNormalizer),
    _core("id", IdNormalizer, "letter+digit codes AB12"),
    _ext(DigitsNormalizer),
    _ext(AcronymNormalizer),
    _ext(EmoticonNormalizer),
    _core("cardinal", CardinalNormalizer, "any remaining integer"),
]
BY_NAME = {rule.name: rule for rule in REGISTRY}

PRESETS = {
    "core": [rule.name for rule in REGISTRY if rule.core],
    "default": [rule.name for rule in REGISTRY if rule.core or rule.default],
    "all": [rule.name for rule in REGISTRY],
    "google": [rule.name for rule in REGISTRY if rule.core or rule.source == "google"],
}

# Google's reading conventions (Sodimana et al. 2018), as rule options
STYLES = {
    "khmer_tn": {},
    "google": {
        "fraction": {"part_word": "លើ"},
        "measure_ext": {"part_word": "លើ", "fraction_reading": "number"},
        "range": {"connector": L.RANGE_WORD_GOOGLE},
        "range_unit": {"connector": L.RANGE_WORD_GOOGLE, "fraction_reading": "number",
                       "time_period": "google"},
        "time": {"period": "google"},
        "time_ext": {"period": "google", "midnight": L.MIDNIGHT},
        "telephone": {"grouping": "groups"},
        "decimal": {"fraction_reading": "number"},
        "percent": {"fraction_reading": "number"},
        "measure": {"fraction_reading": "number"},
        "money": {"dollar_word": L.USD_GOOGLE},
        "money_ext": {"usd_word": L.USD_GOOGLE, "fraction_reading": "number"},
        "url": {"dot_word": L.URL_DOT_GOOGLE},
        "dimension": {"fraction_reading": "number"},
        "duration_ext": {"fraction_reading": "number"},
        "dot_thousands": {"fraction_reading": "number"},
    },
}


def resolve(rules="default", enable=(), disable=()):
    """Return the ordered list of rule names to run."""
    if isinstance(rules, str):
        if rules not in PRESETS:
            raise ValueError(f"unknown preset {rules!r}; choose from {sorted(PRESETS)}")
        chosen = set(PRESETS[rules])
    else:
        chosen = set()
        for name in rules:
            chosen.update(PRESETS[name] if name in PRESETS else [_check(name)])
    chosen |= {_check(name) for name in enable}
    chosen -= {_check(name) for name in disable}
    return [rule.name for rule in REGISTRY if rule.name in chosen]


def _check(name):
    if name not in BY_NAME:
        raise ValueError(f"unknown rule {name!r}; available: {', '.join(BY_NAME)}")
    return name


def build(names, style="khmer_tn", options=None, decimal_convention="web"):
    """Instantiate rules in priority order with style + user options."""
    if style not in STYLES:
        raise ValueError(f"unknown style {style!r}; choose from {sorted(STYLES)}")
    opts = {k: dict(kwargs) for k, kwargs in STYLES[style].items()}
    if decimal_convention == "official":
        opts.setdefault("decimal", {}).update(decimal_sep=",", thousands_sep=".")
    for k, kwargs in (options or {}).items():
        _check(k)
        opts.setdefault(k, {}).update(kwargs)
    return [BY_NAME[name].factory(**opts.get(name, {})) for name in names]


def rules_table() -> str:
    """Human-readable list of every rule, in priority order."""
    rows = [f"{'rule':14s} {'category':10s} {'source':9s} {'default':8s} description",
            "-" * 100]
    for rule in REGISTRY:
        dflt = "core" if rule.core else ("on" if rule.default else "opt-in")
        rows.append(f"{rule.name:14s} {rule.category:10s} {rule.source:9s} {dflt:8s} {rule.description}")
    return "\n".join(rows)
