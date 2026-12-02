# Portions of this file are adapted from Google's Khmer text-normalization
# grammars (https://github.com/google/language-resources, km/textnorm/),
# Copyright 2018 Google LLC, licensed under the Apache License, Version 2.0
# (see khmer_nlp_toolkits/verbalize/lexicon/LICENSE-APACHE-2.0 and .../lexicon/NOTICE).
# Modified (khmer_tn, now khmer_nlp_toolkits.verbalize): the Thrax/FST rules and word lists were re-implemented
# in Python; changes from the original are described in the docstring below.
"""MEASURE_EXT — measurements beyond the core MEASURE unit list.

Ported from Google's km/textnorm measure.grm (+ universal SI/power/per units):
  * SI prefix x unit:      48 kHz, 200 MW, 1013 hPa, 5 GB, 100 Kbps, 3 ms
  * powers:                3 m2, 9 m^2, 12 km³, 3 cm2
  * "per" units:           5 kg/m2, 100 m/s, 17 គីឡូម៉ែត្រ/ម៉ោង, 20 km per h
  * Khmer abbreviations:   17 គ.ម./ម៉., 1000 ម.ម., 0.9 គ.ក្រ., 87.12 ល.
  * fractions as amount:   1/2 km, 2 1/2 kg
  * imperial:              6 ft, 5'10", 3 lbs, 60 mph
  * coordinates (khmer_tn): 11°33'N  -> ដប់មួយដឺក្រេ សាមសិបបីនាទី ខាងជើង
  * Khmer unit word + per: 17 គីឡូម៉ែត្រ/ម៉ោង -> …ក្នុងមួយម៉ោង

Units of the core MEASURE rule read exactly as before, so turning this rule
on never changes a reading the core rule already produces.
"""

import re

from .base import ExtRule
from ..categories.measure import UNITS as CORE_UNITS
from ..categories.fraction import PART
from ..lexicon import google_km as L
from ..utils.amount import AMOUNT, read_amount, compile_alts
from ..utils.digits import to_int
from ..utils.number_reader import read_int

# ------------------------------------------------------------ unit table ---
ATOMS = {}
for _base, (_name, _prefixes) in L.SI_BASE.items():
    if _base not in L.SI_NO_BARE:
        ATOMS[_base] = _name
    for _p in _prefixes:
        ATOMS[_p + _base] = L.SI_PREFIX[_p] + _name
ATOMS.update(L.ENGLISH_UNITS)
ATOMS.update(CORE_UNITS)                 # core spellings win
for _w in L.KHMER_UNIT_WORDS:
    ATOMS[_w] = _w

# time units allowed only after "per" ("km/h", "m/s")
DENOMINATORS = dict(ATOMS)
DENOMINATORS.update({"h": "ម៉ោង", "hr": "ម៉ោង", "min": "នាទី", "s": "វិនាទី",
                     "sec": "វិនាទី", "day": "ថ្ងៃ", "d": "ថ្ងៃ"})
for _w in L.KHMER_TIME_UNIT_WORDS + ["នាក់"]:
    DENOMINATORS[_w] = _w

_KH = "ក-៿"


def _abbr_patterns():
    """Regex for Khmer dotted abbreviations, plus key normalizer."""
    pats = []
    for letters, (_exp, undotted_ok) in L.KHMER_ABBR_UNITS.items():
        esc = [re.escape(x) for x in letters]
        if len(esc) == 1:
            pats.append(esc[0] + r"\.")                         # ក.  ម.  ល.
        else:
            pats.append(r"\.\s?".join(esc) + r"\.?")            # គ.ម(.)
            if undotted_ok:
                pats.append("".join(esc))                       # គម
    pats.sort(key=len, reverse=True)
    return "(?:" + "|".join(pats) + rf")(?![{_KH}])"


KHMER_ABBR = {"".join(k): v[0] for k, v in L.KHMER_ABBR_UNITS.items()}
_ABBR_RE = _abbr_patterns()

_LATIN_ATOMS = [a for a in ATOMS if a[0] < "ក" or a[0] > "៿"]
_KHMER_WORDS = [a for a in ATOMS if "ក" <= a[0] <= "៿"]
_ATOM = (
    "(?:" + _ABBR_RE
    + "|" + compile_alts(_LATIN_ATOMS).pattern + r"(?![A-Za-z])" + ")"
)
# a unit word already written in Khmer is only rewritten when it has a
# "per" part (17 គីឡូម៉ែត្រ/ម៉ោង); "96.97 ម៉ែត្រ" is left to DECIMAL/CARDINAL,
# which is how the corpus annotates it
_KHMER_WORD_ATOM = compile_alts(_KHMER_WORDS).pattern
_DEN_LATIN = [a for a in DENOMINATORS if a[0] < "ក" or a[0] > "៿"]
_DEN_KHMER = [a for a in DENOMINATORS if "ក" <= a[0] <= "៿"]
_DENOM = (
    "(?:" + _ABBR_RE
    + "|" + compile_alts(_DEN_LATIN).pattern + r"(?![A-Za-z])"
    + "|" + compile_alts(_DEN_KHMER).pattern + ")"
)
_POWER = r"(?:\^?[23]|[²³])"
_PER = r"(?:\s?/\s?|\s+per\s+|\s?ក្នុងមួយ\s?)"

# full unit expression, e.g. "km/h", "m^2", "គ.ម./ម៉.", "kg/m2"
UNIT_RE = (rf"(?:{_ATOM}{_POWER}?(?:{_PER}{_DENOM}{_POWER}?)?"
           rf"|(?:{_KHMER_WORD_ATOM}){_PER}{_DENOM}{_POWER}?)")
_ATOM_C = re.compile(rf"{_ATOM}|{_KHMER_WORD_ATOM}")
_DENOM_C = re.compile(_DENOM)
_POWER_C = re.compile(_POWER)
_PER_C = re.compile(_PER)


def _lookup(tok: str, table) -> str:
    if tok in table:
        return table[tok]
    key = re.sub(r"[.\s]", "", tok)
    if key in KHMER_ABBR:
        return KHMER_ABBR[key]
    return table[tok.strip()]


def _power_word(pwr: str) -> str:
    return L.SQUARE if pwr[-1] in "2²" else L.CUBIC


def read_unit(expr: str) -> str:
    """'km/h' -> 'គីឡូម៉ែត្រក្នុងមួយម៉ោង'; 'm^2' -> 'ម៉ែត្រការ៉េ'."""
    if expr in CORE_UNITS:                     # identical to core MEASURE
        return CORE_UNITS[expr]
    match = _ATOM_C.match(expr)
    out = _lookup(match.group(0), ATOMS)
    pos = match.end()
    pwr = _POWER_C.match(expr, pos)
    if pwr:
        out += _power_word(pwr.group(0))
        pos = pwr.end()
    per = _PER_C.match(expr, pos)
    if per:
        pos = per.end()
        den = _DENOM_C.match(expr, pos)
        out += L.PER + _lookup(den.group(0), DENOMINATORS)
        pos = den.end()
        pwr = _POWER_C.match(expr, pos)
        if pwr:
            out += _power_word(pwr.group(0))
            pos = pwr.end()
    if pos != len(expr):
        raise ValueError(expr)
    return out


def is_khmer_word_unit(expr: str) -> bool:
    """True when `expr` is a unit word already written in Khmer script."""
    return expr in _KHMER_WORDS


_FRAC = r"(?:[0-9០-៩]+\s+)?[0-9០-៩]+/[0-9០-៩]+"

_DIRECTIONS = {"N": "ខាងជើង", "S": "ខាងត្បូង", "E": "ខាងកើត", "W": "ខាងលិច"}


class MeasureExtNormalizer(ExtRule):
    """SI prefix units (kHz, MW, GB), powers (m2, km³), per-units (kg/m2), Khmer abbreviations (គ.ម., ម.ម.),
    fractions, ft/in, coordinates.
    """

    name = "measure_ext"
    category = "MEASURE"
    description = ("SI prefix units (kHz, MW, GB), powers (m2, km³), per-units "
                   "(kg/m2), Khmer abbreviations (គ.ម., ម.ម.), fractions, ft/in, "
                   "coordinates")

    def __init__(self, fraction_reading: str = "digits", part_word: str = PART,
                 attached_units: bool = False):
        """attached_units: also read new Latin units written without a space
        ("220V", "5GB"). Off by default: "1805V" / "566772KB" are usually codes.
        Core units ("10km", "5kg") are always read, as before."""
        super().__init__()
        self.fraction_reading = fraction_reading
        self.part_word = part_word
        self.attached_units = attached_units
        bnd = r"(?<![0-9០-៩A-Za-z.,/])"
        # coordinates first (they contain ° and ')
        self.add(rf"{bnd}([0-9០-៩]{{1,3}})°\s?([0-9០-៩]{{1,2}})['′]\s?"
                 rf"(?:([0-9០-៩]{{1,2}}(?:\.[0-9០-៩]+)?)[\"″]\s?)?([NSEW])?(?![A-Za-z])",
                 self._dms)
        self.add(rf"{bnd}([0-9០-៩]+)['′]\s?([0-9០-៩]+)(?:\"|″|'')", self._feet_inches)
        self.add(rf"{bnd}({_FRAC})(\s*)({UNIT_RE})(?![0-9០-៩A-Za-z])", self._fraction)
        self.add(rf"{bnd}({AMOUNT})(\s*)({UNIT_RE})(?![0-9០-៩A-Za-z])", self._amount)

    def _num(self, amount: str) -> str:
        return read_amount(amount, self.fraction_reading)

    def _join(self, number: str, space: str, unit_expr: str) -> str:
        if not space and not self.attached_units:
            first = _ATOM_C.match(unit_expr).group(0)
            if first in _LATIN_ATOMS and first not in CORE_UNITS:
                raise ValueError("attached non-core unit")   # leave to ID/CARDINAL
        unit = read_unit(unit_expr)
        # a unit already written in Khmer keeps its original spacing
        sep = space if is_khmer_word_unit(unit_expr) else ""
        return number + sep + unit

    def _amount(self, match):
        return self._join(self._num(match.group(1)), match.group(2), match.group(3))

    def _fraction(self, match):
        txt = match.group(1)
        whole, _, frac = txt.rpartition(" ") if " " in txt.strip() else ("", "", txt)
        num, den = frac.split("/")
        spoken = read_int(to_int(num)) + self.part_word + read_int(to_int(den))
        if whole.strip():
            spoken = read_int(to_int(whole.strip())) + " " + spoken
        return self._join(spoken, match.group(2), match.group(3))

    @staticmethod
    def _feet_inches(match):
        return (read_int(to_int(match.group(1))) + L.ENGLISH_UNITS["ft"] + " "
                + read_int(to_int(match.group(2))) + L.ENGLISH_UNITS["inch"])

    def _dms(self, match):
        out = read_int(to_int(match.group(1))) + "ដឺក្រេ " + read_int(to_int(match.group(2))) + "នាទី"
        if match.group(3):
            out += " " + self._num(match.group(3)) + "វិនាទី"
        if match.group(4):
            out += " " + _DIRECTIONS[match.group(4)]
        return out
