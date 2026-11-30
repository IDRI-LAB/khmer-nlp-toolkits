"""PERCENT: 50% -> ហាសិបភាគរយ, ‰ -> ភាគពាន់."""

import re

from .base import BaseNormalizer
from ..utils.amount import read_fraction
from ..utils.digits import khmer_to_arabic
from ..utils.number_reader import read_int

_SIGNS = {"%": "ភាគរយ", "‰": "ភាគពាន់"}
_AMT = r"[0-9០-៩]+(?:,[0-9០-៩]{3})*(?:\.[0-9០-៩]+)?"


class PercentNormalizer(BaseNormalizer):
    """PERCENT category normalizer."""

    category = "PERCENT"
    pattern = re.compile(rf"(?<![0-9០-៩])({_AMT})\s*([%‰])")

    def __init__(self, fraction_reading: str = "digits"):
        self.fraction_reading = fraction_reading

    def expand(self, match: re.Match) -> str:
        amt = khmer_to_arabic(match.group(1)).replace(",", "")
        whole_s, _, frac_s = amt.partition(".")
        whole = int(whole_s) if whole_s else 0
        num = read_int(whole) + (("ក្បៀស" + read_fraction(frac_s, self.fraction_reading)) if frac_s else "")
        return num + _SIGNS[match.group(2)]
