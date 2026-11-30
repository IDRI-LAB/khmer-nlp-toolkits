# Portions of this file are adapted from Google's Khmer text-normalization
# grammars (https://github.com/google/language-resources, km/textnorm/),
# Copyright 2018 Google LLC, licensed under the Apache License, Version 2.0
# (see khmer_nlp_toolkits/verbalize/lexicon/LICENSE-APACHE-2.0 and .../lexicon/NOTICE).
# Modified (khmer_tn, now khmer_nlp_toolkits.verbalize): the Thrax/FST rules and word lists were re-implemented
# in Python; changes from the original are described in the docstring below.
"""Number extensions — from Google's universal number rules.

MINUS_SIGN     -5 -> ដកប្រាំ, -4.5, −3 អង្សាសេ, -5°C (only a sign that is not
               between two numbers, so 2020-2026 stays a RANGE)
DOT_THOUSANDS  1.001.001 / 123.456.789 -> cardinal;  1.234,5 -> decimal
               (two or more "." groups can only be thousands separators)
DIGITS         leading-zero numbers read digit by digit: 007, លេខ 0123
ROMAN          Roman numerals after a counting word: ជំពូក IV -> ជំពូកទីបួន,
               សតវត្សរ៍ទី XXI -> សតវត្សរ៍ទីម្ភៃមួយ, Chapter II
VERSION        v1.2.3, version 2.0 -> វី មួយ ចុច ពីរ ចុច បី
"""

import re

from .base import ExtRule
from ..utils.amount import read_fraction, space_digits
from ..utils.digits import to_int, khmer_to_arabic
from ..utils.number_reader import read_int, MINUS

_D = "[0-9០-៩]"


class MinusSignNormalizer(ExtRule):
    """Negative numbers: -5 -> ដកប្រាំ, -4.5, −3 អង្សាសេ."""

    name = "minus_sign"
    category = "CARDINAL"
    description = "negative numbers: -5 -> ដកប្រាំ, -4.5, −3 អង្សាសេ"

    def __init__(self, word: str = MINUS):
        super().__init__()
        self.word = word
        # ASCII hyphen only at a word start; U+2212 MINUS SIGN anywhere
        self.add(rf"(?:(?<![0-9០-៩A-Za-zក-៿.,)\]\-–—/:])-|−)(?={_D})", self._sign)

    def _sign(self, _match):
        return self.word


class DotThousandsNormalizer(ExtRule):
    """1.001.001 / 123.456.789 read as one number; 1.234,5 as a decimal."""

    name = "dot_thousands"
    category = "CARDINAL"
    description = "1.001.001 / 123.456.789 read as one number; 1.234,5 as a decimal"

    def __init__(self, fraction_reading: str = "digits"):
        super().__init__()
        self.fraction_reading = fraction_reading
        bnd, end_guard = r"(?<![0-9០-៩.,])", r"(?![0-9០-៩.,])"
        self.add(rf"{bnd}(?P<i>[1-9១-៩]{_D}{{0,2}}(?:\.{_D}{{3}}){{2,}})(?:,(?P<f>{_D}+))?{end_guard}", self._expand)
        self.add(rf"{bnd}(?P<i>[1-9១-៩]{_D}{{0,2}}\.{_D}{{3}}),(?P<f>{_D}+){end_guard}", self._expand)

    def _expand(self, match):
        out = read_int(to_int(match.group("i").replace(".", "")))
        if match.group("f"):
            out += "ក្បៀស" + read_fraction(match.group("f"), self.fraction_reading)
        return out


class DigitsNormalizer(ExtRule):
    """Leading-zero numbers read digit by digit (007, លេខ 0123)."""

    name = "digits"
    category = "DIGIT"
    description = "leading-zero numbers read digit by digit (007, លេខ 0123)"

    def __init__(self):
        super().__init__()
        self.add(rf"(?<![0-9០-៩.,:/\-A-Za-z])[0០]{_D}+(?![0-9០-៩.,:/\-A-Za-z])", self._expand)

    @staticmethod
    def _expand(match):
        return space_digits(match.group(0))


_ROMAN = r"M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})"
_ROMAN_VALUES = {"M": 1000, "D": 500, "C": 100, "L": 50, "X": 10, "V": 5, "I": 1}
# counting words after which a Roman numeral is a number
_ROMAN_CTX_KM = r"ជំពូក|មាត្រា|ផ្នែក|ភាគ|សតវត្សរ៍|សតវត្ស|កថាខណ្ឌ|លើក|ទី|ព្រះបាទ"
_ROMAN_CTX_EN = r"Chapter|Part|Section|Article|Volume|Vol\.|Book|Phase|Level|Class|World War"


def roman_to_int(roman_text: str) -> int:
    """'XXI' -> 21 (subtractive notation)."""
    total, prev = 0, 0
    for char in reversed(roman_text):
        value = _ROMAN_VALUES[char]
        total = total - value if value < prev else total + value
        prev = max(prev, value)
    return total


class RomanNormalizer(ExtRule):
    """Roman numerals after a counting word: ជំពូក IV -> ជំពូកទីបួន, សតវត្សរ៍ XXI."""

    name = "roman"
    category = "ORDINAL"
    description = "Roman numerals after a counting word: ជំពូក IV -> ជំពូកទីបួន, សតវត្សរ៍ XXI"

    def __init__(self, add_ti: bool = True):
        super().__init__()
        self.add_ti = add_ti
        self.add(rf"(?P<ctx>(?:{_ROMAN_CTX_KM})(?:\s*ទី)?)(?P<ws>\s*)(?P<r>{_ROMAN})\.?(?![A-Za-z0-9])", self._km)
        self.add(rf"(?P<ctx>\b(?:{_ROMAN_CTX_EN}))(?P<ws>\s+)(?P<r>{_ROMAN})\.?(?![A-Za-z0-9])", self._en)

    @staticmethod
    def _value(roman):
        if not roman:
            raise ValueError
        return read_int(roman_to_int(roman))

    def _km(self, match):
        ctx = match.group("ctx")
        ctx_clean = re.sub(r"\s+", "", ctx)
        ti_word = "" if (not self.add_ti or ctx_clean.endswith("ទី") or ctx_clean == "ព្រះបាទ") else "ទី"
        return ctx_clean + ti_word + self._value(match.group("r"))

    def _en(self, match):
        return match.group("ctx") + match.group("ws") + self._value(match.group("r"))


class VersionNormalizer(ExtRule):
    """Software versions v1.2.3, version 2.0 -> វី មួយ ចុច ពីរ ចុច បី."""

    name = "version"
    category = "VERSION"
    default = False
    description = "software versions v1.2.3, version 2.0 -> វី មួយ ចុច ពីរ ចុច បី"

    def __init__(self, dot_word: str = "ចុច"):
        super().__init__()
        self.dot_word = dot_word
        self.add(rf"(?<![A-Za-z0-9])(?P<v>[vV])(?P<n>{_D}+(?:\.{_D}+)+)(?![0-9A-Za-z])", self._expand)
        self.add(rf"(?P<kw>(?:version|Version|កំណែ|ជំនាន់)\s*)(?P<n>{_D}+(?:\.{_D}+)+)(?![0-9])", self._expand)
        self.add(rf"(?<![0-9០-៩.,])(?P<n>{_D}+\.{_D}+\.{_D}+(?:\.{_D}+)*)(?![0-9០-៩.,])", self._expand)

    def _expand(self, match):
        groups = match.groupdict()
        nums = khmer_to_arabic(groups["n"]).split(".")
        body = f" {self.dot_word} ".join(read_int(int(x)) for x in nums)
        if groups.get("v"):
            return "វី " + body
        return (groups.get("kw") or "") + body
