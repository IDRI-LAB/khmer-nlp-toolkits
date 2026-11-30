# Portions of this file are adapted from Google's Khmer text-normalization
# grammars (https://github.com/google/language-resources, km/textnorm/),
# Copyright 2018 Google LLC, licensed under the Apache License, Version 2.0
# (see khmer_nlp_toolkits/verbalize/lexicon/LICENSE-APACHE-2.0 and .../lexicon/NOTICE).
# Modified (khmer_tn, now khmer_nlp_toolkits.verbalize): the Thrax/FST rules and word lists were re-implemented
# in Python; changes from the original are described in the docstring below.
"""Typed ranges, ratios and dimensions — Google's connector.grm.

RANGE_UNIT  ranges whose ends carry a currency, unit, percent or time:
              199-483 ដុល្លារ  -> មួយរយកៅសិបប្រាំបួនដល់បួនរយប៉ែតសិបបី ដុល្លារ
              $10-$20          -> ដប់ដល់ម្ភៃដុល្លារ
              10-20 km         -> ដប់ដល់ម្ភៃគីឡូម៉ែត្រ
              8:00-10:30       -> ម៉ោងប្រាំបីដល់ម៉ោងដប់ សាមសិបនាទី
              1.5-2.5          -> មួយក្បៀសប្រាំដល់ពីរក្បៀសប្រាំ
            Before this rule, MONEY claimed "483 ដុល្លារ" and left "199-" unread
            (1,730 corpus sentences).
RATIO       3:1:2 -> បីទល់មួយទល់ពីរ;  សមាមាត្រ 1:2.  Valid clock times are left to TIME.
DIMENSION   3x4 m, 1920×1080 -> …គុណនឹង…
"""

import re

from .base import ExtRule
from .measure_ext import UNIT_RE, read_unit
from .money_ext import _FORMS, _SCALES, currency_code, check_attached, MoneyExtNormalizer
from ..categories.range import CONNECTOR
from ..categories.time import TimeNormalizer
from ..lexicon import google_km as L
from ..utils.amount import AMOUNT, read_amount, split_amount, compile_alts
from ..utils.digits import to_int
from ..utils.number_reader import read_int

_D = "[0-9០-៩]"
_DASH = r"\s?[-–—]\s?"
_B = r"(?<![0-9០-៩A-Za-z.,\-–—/:])"
_E = r"(?![0-9០-៩])"
_LAT = r"(?![A-Za-z])"
_CUR = rf"(?:{_FORMS}){_LAT}"
_TIME = rf"{_D}{{1,2}}:{_D}{{2}}(?::{_D}{{2}})?"

# Khmer words that may follow a numeric range; the range is read and the
# word is left untouched (this is how the corpus gold annotates them)
_FOLLOW_WORDS = compile_alts(
    L.KHMER_CURRENCY_WORDS + L.KHMER_UNIT_WORDS + L.KHMER_TIME_UNIT_WORDS
    + ["ភាគរយ", "នាក់", "គ្រឿង", "ដង", "ឆ្នាំ"]
).pattern


class RangeUnitNormalizer(ExtRule):
    """Ranges with currency/unit/percent/time (199-483 ដុល្លារ, $10-$20, 10-20 km, 8:00-10:00), decimal
    ranges.
    """

    name = "range_unit"
    category = "RANGE"
    description = "ranges with currency/unit/percent/time (199-483 ដុល្លារ, $10-$20, 10-20 km, 8:00-10:00), decimal ranges"

    def __init__(self, connector: str = CONNECTOR, fraction_reading: str = "digits",
                 time_period: bool = False):
        super().__init__()
        self.connector = connector
        self.fraction_reading = fraction_reading
        self.money = MoneyExtNormalizer(fraction_reading=fraction_reading)
        self.time = TimeNormalizer(period=time_period)
        amt_a, amt_b = rf"(?P<a>{AMOUNT})", rf"(?P<b>{AMOUNT})"
        # time:   [ម៉ោង] 8:00 - [ម៉ោង] 10:30   /  8 - 10:30  /  8:30 - 10
        self.add(rf"(?P<h>ម៉ោង\s*)?{_B}(?P<t1>{_TIME}|{_D}{{1,2}}){_DASH}(?:ម៉ោង\s*)?(?P<t2>{_TIME}){_E}",
                 self._time)
        self.add(rf"(?P<h>ម៉ោង\s*)?{_B}(?P<t1>{_TIME}){_DASH}(?:ម៉ោង\s*)?(?P<t2>{_D}{{1,2}}){_E}",
                 self._time)
        # numeric range followed by a Khmer currency/unit word (word kept as-is)
        self.add(rf"{_B}{amt_a}{_DASH}{amt_b}{_E}(?=\s*(?:{_FOLLOW_WORDS}))", self._plain)
        # money:  $10-$20,  10-20$,  USD 5-10 លាន,  €5-€8
        self.add(rf"(?<![A-Za-z0-9០-៩])(?P<c1>{_CUR})(?P<w1>\s?){amt_a}{_DASH}(?:(?P<c2>{_CUR})\s?)?{amt_b}"
                 rf"(?:\s*(?P<sc>{_SCALES}){_LAT})?{_E}", self._money, re.IGNORECASE)
        self.add(rf"{_B}{amt_a}(?:\s?(?P<c1>{_CUR}))?{_DASH}{amt_b}(?:\s*(?P<sc>{_SCALES}){_LAT})?(?P<w2>\s?)"
                 rf"(?P<c2>{_CUR})", self._money, re.IGNORECASE)
        # percent: 10-20%, 10%-20%
        self.add(rf"{_B}{amt_a}\s?[%‰]?{_DASH}{amt_b}\s?(?P<p>[%‰])", self._percent)
        # measure with written unit: 10-20 km, 10km-20km, 5-7 គ.ម.
        self.add(rf"{_B}{amt_a}(?:\s?(?P<u1>{UNIT_RE}))?{_DASH}{amt_b}\s?(?P<u2>{UNIT_RE})(?![0-9០-៩A-Za-z])",
                 self._measure)
        # decimal range: 1.5-2.5
        self.add(rf"{_B}(?P<a>{_D}+\.{_D}+|{_D}+){_DASH}(?P<b>{_D}+\.{_D}+|{_D}+)(?![0-9០-៩.,\-–—/])",
                 self._decimal)

    def _n(self, amount):
        return read_amount(amount, self.fraction_reading)

    def _plain(self, match):
        return self._n(match.group("a")) + self.connector + self._n(match.group("b"))

    def _decimal(self, match):
        if "." not in match.group("a") + match.group("b"):
            return match.group(0)                          # int-int: core RANGE
        return self._plain(match)

    def _percent(self, match):
        word = "ភាគរយ" if match.group("p") == "%" else "ភាគពាន់"
        return self._plain(match) + word

    def _measure(self, match):
        unit1, unit2 = match.group("u1"), match.group("u2")
        if unit1 and read_unit(unit1) != read_unit(unit2):
            return (self._n(match.group("a")) + read_unit(unit1) + self.connector
                    + self._n(match.group("b")) + read_unit(unit2))
        return self._plain(match) + read_unit(unit2)

    def _money(self, match):
        cur1, cur2 = match.group("c1"), match.group("c2")
        groups = match.groupdict()
        check_attached(cur1 or cur2, groups.get("w1") or groups.get("w2") or groups.get("sc") or "")
        code = currency_code(cur1 or cur2)
        if cur1 and cur2 and currency_code(cur1) != currency_code(cur2):
            return match.group(0)
        scale = match.group("sc")
        major, minor = self.money.names(code)
        _, frac_a = split_amount(match.group("a"))
        _, frac_b = split_amount(match.group("b"))
        if (frac_a or frac_b) and minor and not scale:            # $1.50-$2.75: read both in full
            return (self.money.read(match.group("a"), code) + self.connector
                    + self.money.read(match.group("b"), code))
        scale = (L.MONEY_SCALES.get(scale) or L.MONEY_SCALES[scale.lower()]) if scale else ""
        return self._plain(match) + scale + major

    def _time(self, match):
        def one(tval):
            if ":" in tval:
                tmatch = self.time.pattern.fullmatch(tval)
                out = self.time.expand(tmatch)
                if out == tval:
                    raise ValueError(tval)
                return out
            num = to_int(tval)
            if not 0 <= num <= 24:
                raise ValueError(tval)
            return "ម៉ោង" + read_int(num)
        return one(match.group("t1")) + self.connector + one(match.group("t2"))


_RATIO_KW = r"សមាមាត្រ|អនុបាត|ផលធៀប|ពិន្ទុ|ratio|score"


class RatioNormalizer(ExtRule):
    """Ratios 3:1:2, សមាមាត្រ 1:2 -> …ទល់… (valid clock times stay TIME)."""

    name = "ratio"
    category = "RATIO"
    description = "ratios 3:1:2, សមាមាត្រ 1:2 -> …ទល់… (valid clock times stay TIME)"

    def __init__(self, word: str = L.RATIO_WORD):
        super().__init__()
        self.word = word
        self.add(rf"(?P<kw>(?:{_RATIO_KW})\s*){_B}(?P<r>{_D}+(?::{_D}+)+){_E}", self._kw, re.IGNORECASE)
        self.add(rf"{_B}(?P<r>{_D}+(?::{_D}+)+){_E}", self._bare)

    def _read(self, ratio):
        return self.word.join(read_int(to_int(amount)) for amount in ratio.split(":"))

    def _kw(self, match):
        return match.group("kw") + self._read(match.group("r"))

    def _bare(self, match):
        parts = match.group("r").split(":")
        looks_like_time = (
            len(parts) in (2, 3) and to_int(parts[0]) <= 24
            and all(len(p) == 2 and to_int(p) <= 59 for p in parts[1:])
        )
        return match.group(0) if looks_like_time else self._read(match.group("r"))


class DimensionNormalizer(ExtRule):
    """Dimensions 3x4 m, 1920×1080 -> …គុណនឹង…."""

    name = "dimension"
    category = "MEASURE"
    description = "dimensions 3x4 m, 1920×1080 -> …គុណនឹង…"

    def __init__(self, word: str = L.BY_WORD, fraction_reading: str = "digits"):
        super().__init__()
        self.word = word
        self.fraction_reading = fraction_reading
        num = rf"{_D}+(?:\.{_D}+)?"
        self.add(rf"(?<![0-9០-៩A-Za-z.,])(?P<a>{num})\s?[x×X]\s?(?P<b>{num})(?:\s?[x×X]\s?(?P<c>{num}))?"
                 rf"(?:\s?(?P<u>{UNIT_RE}))?(?![0-9០-៩A-Za-z])", self._expand)

    def _expand(self, match):
        parts = [p for p in (match.group("a"), match.group("b"), match.group("c")) if p]
        out = self.word.join(read_amount(p, self.fraction_reading) for p in parts)
        if match.group("u"):
            out += read_unit(match.group("u"))
        return out
