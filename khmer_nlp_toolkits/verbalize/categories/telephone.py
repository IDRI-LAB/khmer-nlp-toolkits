"""TELEPHONE: Cambodian numbers (0xx / +855) read digit by digit."""

import re

from .base import BaseNormalizer
from ..utils.digits import khmer_to_arabic
from ..utils.number_reader import read_int

_SEP = r"[ \u00a0\-]"
_D = "[0-9០-៩]"


def _read_group(group: str) -> str:
    zeros = len(group) - len(group.lstrip("0"))
    rest = group[zeros:]
    return " ".join([read_int(0)] * zeros + ([read_int(int(rest))] if rest else []))


class TelephoneNormalizer(BaseNormalizer):
    """TELEPHONE category normalizer."""

    category = "TELEPHONE"

    def __init__(self, grouping: str = "digits"):
        # "digits": every digit separately (default)
        # "groups": Google style, each written group read as a number, leading
        #           zeros spelled: 012 345 678 -> សូន្យ ដប់ពីរ បីរយសែសិបប្រាំ ...
        if grouping not in ("digits", "groups"):
            raise ValueError(grouping)
        self.grouping = grouping
    pattern = re.compile(
        rf"(?<![0-9០-៩A-Za-z+])\+?(?:855|៨៥៥|[0០])(?:{_SEP}?{_D}){{6,11}}(?![0-9០-៩])"
    )

    def expand(self, match: re.Match) -> str:
        raw = match.group(0)
        digits = "".join(c for c in khmer_to_arabic(raw) if c.isdigit())

        if digits.startswith("855"):
            valid = 8 <= len(digits) - 3 <= 9          # national part after 855
        else:
            valid = 9 <= len(digits) <= 10             # leading-0 form
        if not valid:
            return raw

        groups = [grp for grp in re.split(r"[ \u00a0\-+]", khmer_to_arabic(raw)) if grp]
        if self.grouping == "groups" and len(groups) > 1 and all(len(grp) <= 4 for grp in groups):
            spoken = " ".join(_read_group(grp) for grp in groups)
        else:
            spoken = " ".join(read_int(int(c)) for c in digits)
        return ("បូក " + spoken) if "+" in raw else spoken
