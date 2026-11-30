# Portions of this file are adapted from Google's Khmer text-normalization
# grammars (https://github.com/google/language-resources, km/textnorm/),
# Copyright 2018 Google LLC, licensed under the Apache License, Version 2.0
# (see khmer_nlp_toolkits/verbalize/lexicon/LICENSE-APACHE-2.0 and .../lexicon/NOTICE).
# Modified (khmer_tn, now khmer_nlp_toolkits.verbalize): the Thrax/FST rules and word lists were re-implemented
# in Python; changes from the original are described in the docstring below.
"""Date / time / duration / year extensions — Google's date.grm and time.grm.

DATE_TEXT   dates written with month NAMES, a "." separator, or a weekday:
              15 មករា 2026          -> ថ្ងៃទីដប់ប្រាំ ខែមករា ឆ្នាំពីរពាន់ម្ភៃប្រាំមួយ
              ថ្ងៃទី 5 ខែ មេសា ឆ្នាំ 2024
              ខែមីនា 2020           -> ខែមីនា ឆ្នាំពីរពាន់ម្ភៃ
              15.07.2026            -> ថ្ងៃទីដប់ប្រាំ ខែកក្កដា ឆ្នាំ…
              ថ្ងៃ ច. 15/07/2026      -> ថ្ងៃចន្ទ ថ្ងៃទីដប់ប្រាំ ខែកក្កដា …
              15 Jan 2026           (khmer_tn: English month names)
TIME_EXT    24:00, 8h30 (French style, common in Cambodia), 8:30 AM / 8pm
DURATION_EXT 1h30m, 2h 15m 10s; and "75 វិនាទី" tagged DURATION (text unchanged)
YEAR_SPAN   "ព.ស. 2599", "2569 ព.ស.", "ឆ្នាំ2095" as ONE YEAR span (core YEAR
            splits era and number; the spoken text is the same).
"""

import re

from .base import ExtRule
from ..categories.date import MONTHS
from ..categories.time import HOUR, MINUTE, SECOND, TimeNormalizer
from ..categories.year import ERAS
from ..lexicon import google_km as L
from ..utils.amount import AMOUNT, read_amount, compile_alts
from ..utils.digits import to_int
from ..utils.number_reader import read_int

_D = "[0-9០-៩]"
_KH = "ក-៿"
_B = r"(?<![0-9០-៩A-Za-z.,\-/:])"
_E = r"(?![0-9០-៩])"

_MONTH_KM = compile_alts(L.MONTH_INPUT).pattern
_MONTH_EN = compile_alts(L.MONTH_INPUT_EN).pattern
_MONTH = rf"(?:{_MONTH_KM}|(?i:{_MONTH_EN})\.?(?![A-Za-z]))"
_WD_FULL = compile_alts(L.WEEKDAY_INPUT).pattern
_WD_ABBR = "|".join(re.escape(a) + r"\s?\." for a in sorted(L.WEEKDAY_ABBR, key=len, reverse=True))
_WEEKDAY = rf"(?P<wd>(?:ថ្ងៃ\s*)?(?:{_WD_FULL}|{_WD_ABBR})(?:\s*ទី)?\s*,?\s*)"


def _month_num(tok: str) -> int:
    tok = tok.rstrip(".")
    return L.MONTH_INPUT.get(tok) or L.MONTH_INPUT_EN[tok.lower()]


def _weekday(tok: str) -> str:
    bare = re.sub(r"^ថ្ងៃ\s*|\s*ទី\s*$|[\s,]", "", tok).rstrip(".")
    name = L.WEEKDAY_INPUT.get(bare) or L.WEEKDAY_ABBR[bare]
    return "ថ្ងៃ" + name + " "


def _full(day, month, year, weekday=""):
    out = weekday
    if day is not None:
        if not 1 <= day <= 31:
            raise ValueError(day)
        # "ថ្ងៃចន្ទ ទីដប់ប្រាំ" after a weekday, else "ថ្ងៃទីដប់ប្រាំ"
        out += ("ទី" if weekday else "ថ្ងៃទី") + f"{read_int(day)} "
    out += f"ខែ{MONTHS[month]}"
    if year is not None:
        out += f" ឆ្នាំ{read_int(year)}"
    return out


class DateTextNormalizer(ExtRule):
    """Dates with month names (15 មករា 2026, Jan 15), '.' separator (15.07.2026), weekday names/abbreviations
    (ច. អ. ពុ.).
    """

    name = "date_text"
    category = "DATE"
    description = ("dates with month names (15 មករា 2026, Jan 15), '.' separator (15.07.2026), "
                   "weekday names/abbreviations (ច. អ. ពុ.)")

    def __init__(self):
        super().__init__()
        day = rf"(?:ថ្ងៃទី\s*)?(?P<d>{_D}{{1,2}})"
        year = rf"(?:\s*,?\s*(?:ឆ្នាំ\s*)?(?P<y>{_D}{{4}}){_E})"
        # [weekday] [ថ្ងៃទី] D [ខែ] MONTHNAME [[ឆ្នាំ] YYYY]
        self.add(rf"{_WEEKDAY}?{_B}{day}\s*(?:ខែ\s*)?(?P<m>{_MONTH}){year}?", self._dmy_text)
        # MONTHNAME D, YYYY  (English order)
        self.add(rf"(?<![A-Za-z])(?P<m>(?i:{_MONTH_EN})\.?)\s+(?P<d>{_D}{{1,2}}){year}?{_E}", self._dmy_text)
        # [ខែ] MONTHNAME [ឆ្នាំ] YYYY
        self.add(rf"(?:ខែ\s*)?(?P<m>{_MONTH}){year}", self._my)
        # [weekday] D.M.YYYY  (4-digit year required, so decimals are safe)
        self.add(rf"{_WEEKDAY}?(?:ថ្ងៃទី\s*)?{_B}(?P<d>{_D}{{1,2}})\.(?P<m>{_D}{{1,2}})\.(?P<y>{_D}{{4}}){_E}",
                 self._dmy_num)
        # [weekday|ថ្ងៃទី] D ខែ M [ឆ្នាំ YYYY]   (month as a number)
        self.add(rf"(?:{_WEEKDAY}(?:ថ្ងៃទី\s*)?|ថ្ងៃទី\s*){_B}(?P<d>{_D}{{1,2}})\s*ខែ\s*(?P<m>{_D}{{1,2}}){_E}"
                 rf"(?:\s*ឆ្នាំ\s*(?P<y>{_D}{{4}}){_E})?", self._dmy_num)
        # weekday + numeric d/m/y or d-m-y (the core DATE rule has no weekday)
        self.add(rf"{_WEEKDAY}(?:ថ្ងៃទី\s*)?{_B}(?P<d>{_D}{{1,2}})(?P<s>[/-])(?P<m>{_D}{{1,2}})(?P=s)(?P<y>{_D}{{2,4}}){_E}",
                 self._dmy_num)

    @staticmethod
    def _wd(match):
        weekday_tok = match.groupdict().get("wd")
        return _weekday(weekday_tok) if weekday_tok else ""

    def _dmy_text(self, match):
        year_tok = match.group("y")
        year = to_int(year_tok) if year_tok else None
        return _full(to_int(match.group("d")), _month_num(match.group("m")), year, self._wd(match))

    @staticmethod
    def _my(match):
        return _full(None, _month_num(match.group("m")), to_int(match.group("y")))

    def _dmy_num(self, match):
        month = to_int(match.group("m"))
        if not 1 <= month <= 12:
            raise ValueError(month)
        year_tok = match.group("y")
        return _full(to_int(match.group("d")), month, to_int(year_tok) if year_tok else None, self._wd(match))


def _ampm_period(hour: int, is_pm: bool) -> str:
    if is_pm:
        if hour == 12:
            return "ថ្ងៃត្រង់"
        if 1 <= hour <= 4:
            return "រសៀល"
        if 5 <= hour <= 6:
            return "ល្ងាច"
        return "យប់"
    return L.MIDNIGHT if hour == 12 else "ព្រឹក"


class TimeExtNormalizer(ExtRule):
    """24:00, 8h30 / 08h15 (French style), 8:30 AM, 8pm."""

    name = "time_ext"
    category = "TIME"
    description = "24:00, 8h30 / 08h15 (French style), 8:30 AM, 8pm"

    def __init__(self, period: bool = False, midnight: str = None):
        super().__init__()
        self.period = period
        self.midnight = midnight
        self._core = TimeNormalizer(period=period)
        pre = r"(?:ម៉ោង\s*)?"
        self.add(rf"{pre}{_B}(?P<h>{_D}{{1,2}})(?::(?P<m>{_D}{{2}}))?\s?(?P<ap>[AaPp])\.?\s?[Mm]\.?(?![A-Za-z])",
                 self._ampm)
        self.add(rf"{pre}{_B}(?P<h>24):(?P<m>00)(?::00)?{_E}", self._h24)
        self.add(rf"{pre}{_B}(?P<h>{_D}{{1,2}})h(?P<m>{_D}{{2}})(?![0-9០-៩A-Za-z])", self._hmin)

    def _hmin(self, match):
        hour, minute = to_int(match.group("h")), to_int(match.group("m"))
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError
        return self._core.expand(self._core.pattern.fullmatch(f"{hour}:{minute:02d}"))

    def _h24(self, _match):
        if self.period or self.midnight:
            return HOUR + read_int(12) + (self.midnight or L.MIDNIGHT)
        return HOUR + read_int(24)

    @staticmethod
    def _ampm(match):
        hour = to_int(match.group("h"))
        minute = to_int(match.group("m")) if match.group("m") else 0
        if not (1 <= hour <= 12 and 0 <= minute <= 59):
            raise ValueError
        out = HOUR + read_int(hour) + (" " + read_int(minute) + MINUTE if minute else "")
        return out + _ampm_period(hour, match.group("ap").lower() == "p")


_TIME_WORDS = compile_alts(L.KHMER_TIME_UNIT_WORDS).pattern


class DurationExtNormalizer(ExtRule):
    """1h30m, 2h 15m 10s; number + Khmer time word (75 វិនាទី) tagged DURATION."""

    name = "duration_ext"
    category = "DURATION"
    description = "1h30m, 2h 15m 10s; number + Khmer time word (75 វិនាទី) tagged DURATION"

    def __init__(self, fraction_reading: str = "digits"):
        super().__init__()
        self.fraction_reading = fraction_reading
        self.add(rf"{_B}(?P<h>{_D}+)\s?h\s?(?P<m>{_D}{{1,2}})\s?(?:m|min|mn)(?:\s?(?P<s>{_D}{{1,2}})\s?s)?(?![A-Za-z0-9])",
                 self._hms)
        self.add(rf"{_B}(?P<n>{AMOUNT})(?P<ws>\s*)(?P<u>{_TIME_WORDS})", self._word)

    @staticmethod
    def _hms(match):
        out = read_int(to_int(match.group("h"))) + HOUR + " " + read_int(to_int(match.group("m"))) + MINUTE
        if match.group("s"):
            out += " " + read_int(to_int(match.group("s"))) + SECOND
        return out

    def _word(self, match):
        return read_amount(match.group("n"), self.fraction_reading) + match.group("ws") + match.group("u")


_ERA = r"(?P<era>[ពគ])\s*\.\s*ស\s*\.?"


class YearSpanNormalizer(ExtRule):
    """Era + year as one YEAR span (ព.ស. 2599, 2569 ព.ស., ឆ្នាំ2095); same speech, cleaner tags."""

    name = "year_span"
    category = "YEAR"
    source = "khmer_tn"
    description = "era + year as one YEAR span (ព.ស. 2599, 2569 ព.ស., ឆ្នាំ2095); same speech, cleaner tags"

    def __init__(self):
        super().__init__()
        self.add(rf"{_ERA}(?P<ws>\s*){_B}(?P<y>{_D}{{1,4}}){_E}", self._era_first)
        self.add(rf"{_B}(?P<y>{_D}{{1,4}})(?P<ws>\s*){_ERA}", self._year_first)
        self.add(rf"(?P<k>ឆ្នាំ)(?P<ws>\s*){_B}(?P<y>{_D}{{3,4}}){_E}(?!\s*[-–—/.:]\s*{_D})", self._kw)

    @staticmethod
    def _era_first(match):
        return ERAS[match.group("era")] + (match.group("ws") or " ") + read_int(to_int(match.group("y")))

    @staticmethod
    def _year_first(match):
        return read_int(to_int(match.group("y"))) + (match.group("ws") or " ") + ERAS[match.group("era")]

    @staticmethod
    def _kw(match):
        return match.group("k") + match.group("ws") + read_int(to_int(match.group("y")))
