# Portions of this file are adapted from Google's Khmer text-normalization
# grammars (https://github.com/google/language-resources, km/textnorm/),
# Copyright 2018 Google LLC, licensed under the Apache License, Version 2.0
# (see khmer_nlp_toolkits/verbalize/lexicon/LICENSE-APACHE-2.0 and .../lexicon/NOTICE).
# Modified (khmer_tn, now khmer_nlp_toolkits.verbalize): the Thrax/FST rules and word lists were re-implemented
# in Python; changes from the original are described in the docstring below.
"""MONEY_EXT — currencies and amounts beyond the core MONEY rule.

Ported from Google's km/textnorm money.grm (+ money_major/minor tables):
  * 18 currencies, by symbol, ISO code or name:  €50, 20 EUR, 50 baht, ¥1000
  * scale words:  $5 លាន -> ប្រាំលានដុល្លារ;  $3.5 លាន -> បីក្បៀសប្រាំលានដុល្លារ
                   (khmer_tn: also $5M, $2.5 billion, $10K)
  * khmer_tn: price per unit:  $10/នាក់ -> ដប់ដុល្លារក្នុងមួយនាក់

USD/KHR amounts are read exactly like the core MONEY rule. This rule runs
BEFORE the DATE rules, which fixes a core bug: in "ប្រាក់ខែ 4,467 KHR"
(salary 4,467 riel) the core DATE rule read "ខែ 4" as the month April.
"""

import re

from .base import ExtRule
from .measure_ext import DENOMINATORS, _DENOM, read_unit
from ..lexicon import google_km as L
from ..utils.amount import AMOUNT, POINT, read_fraction, split_amount, compile_alts
from ..utils.number_reader import read_int

_FORMS = compile_alts(L.CURRENCY_FORMS).pattern
_SCALES = compile_alts(L.MONEY_SCALES).pattern
_LAT = r"(?![A-Za-z])"


def check_attached(tok: str, space: str):
    """New Latin-letter codes (RM, Rp, PHP, EUR…) need a space before/after the
    amount: "RM373277" / "PHP56404541" are usually IDs. $/€/៛ symbols and the
    USD/KHR forms the core MONEY rule already accepted stay as they were."""
    if space or not tok.isalpha() or not tok.isascii():
        return
    if currency_code(tok) in ("usd", "khr"):
        return
    raise ValueError("attached currency code")


def currency_code(tok: str) -> str:
    """Map a written currency form ($, EUR, baht, ដុល្លារ …) to its ISO code."""
    if tok in L.CURRENCY_FORMS:
        return L.CURRENCY_FORMS[tok]
    low = tok.lower()
    for k, code_name in L.CURRENCY_FORMS.items():
        if k.lower() == low:
            return code_name
    raise KeyError(tok)


class MoneyExtNormalizer(ExtRule):
    """18 currencies (€ £ ¥ ฿ EUR THB…), scale words ($5 លាន, $2M), price per unit ($10/នាក់)."""

    name = "money_ext"
    category = "MONEY"
    description = "18 currencies (€ £ ¥ ฿ EUR THB…), scale words ($5 លាន, $2M), price per unit ($10/នាក់)"

    def __init__(self, usd_word: str = None, fraction_reading: str = "digits"):
        super().__init__()
        self.usd_word = usd_word
        self.fraction_reading = fraction_reading
        cur = rf"(?P<cur>{_FORMS}){_LAT}"
        cur2 = rf"(?P<cur2>{_FORMS}){_LAT}"
        amt = rf"(?P<amt>{AMOUNT})"
        scale = rf"(?:\s*(?P<scale>{_SCALES}){_LAT})"
        per = rf"(?:\s?/\s?(?P<per>{_DENOM}))"
        bnd = r"(?<![0-9០-៩A-Za-z.,\-–—])"
        # CUR AMT [SCALE] [/UNIT]      $5 លាន, €50, USD 2.5M, $10/នាក់
        self.add(rf"(?<![A-Za-z0-9០-៩]){cur}(?P<w1>\s?){amt}{scale}?{per}?(?![0-9០-៩])",
                 self._expand, re.IGNORECASE)
        # AMT [SCALE] CUR [/UNIT]      50€, 20 EUR, 2 លាន USD, 50 baht
        self.add(rf"{bnd}{amt}{scale}?(?P<w2>\s?){cur2}{per}?", self._expand, re.IGNORECASE)

    # ------------------------------------------------------------------ #
    def names(self, code):
        """(major, minor) unit words for `code`, honouring usd_word."""
        major, minor = L.CURRENCIES[code]
        if code == "usd" and self.usd_word:
            major = self.usd_word
        return major, minor

    def _expand(self, match):
        groups = match.groupdict()
        tok = groups.get("cur") or groups.get("cur2")
        check_attached(tok, groups.get("w1") or groups.get("w2") or groups.get("scale") or "")
        code = currency_code(tok)
        scale = groups.get("scale")
        per = groups.get("per")
        out = self.read(groups["amt"], code, scale)
        if per:
            out += L.PER + (DENOMINATORS.get(per) or read_unit(per))
        return out

    def read(self, amount: str, code: str, scale: str = None) -> str:
        """Spoken form of `amount` in currency `code`, with an optional scale word."""
        major, minor = self.names(code)
        whole, frac = split_amount(amount)
        if scale:                                   # 3.5 លាន -> បីក្បៀសប្រាំលាន
            scale_out = L.MONEY_SCALES.get(scale) or L.MONEY_SCALES[scale.lower()]
            num = read_int(whole) + (POINT + read_fraction(frac, self.fraction_reading) if frac else "")
            return num + scale_out + major
        if frac and minor:                          # 2.50 -> ពីរ…ហាសិបសេន
            cents = int((frac + "00")[:2])
            if whole == 0 and cents:
                return read_int(cents) + minor
            return read_int(whole) + major + (read_int(cents) + minor if cents else "")
        if frac:
            return read_int(whole) + major + POINT + read_fraction(frac, self.fraction_reading)
        return read_int(whole) + major
