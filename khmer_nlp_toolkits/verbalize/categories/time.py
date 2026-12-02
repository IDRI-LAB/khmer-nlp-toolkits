"""TIME: H:MM[:SS] -> ម៉ោង..., optional 12h day-period words."""

import re

from .base import BaseNormalizer
from ..utils.digits import to_int
from ..utils.number_reader import read_int

HOUR = "ម៉ោង"
MINUTE = "នាទី"
SECOND = "វិនាទី"


# day-period words (broadcast convention), used when period=True
def _period(h24: int) -> str:
    if 5 <= h24 <= 11:
        return "ព្រឹក"
    if h24 == 12:
        return "ថ្ងៃត្រង់"
    if 13 <= h24 <= 16:
        return "រសៀល"
    if 17 <= h24 <= 18:
        return "ល្ងាច"
    return "យប់"  # 19-23, 0-4


def _period_google(h24: int) -> str:
    """Google's scheme (Sodimana et al. 2018, verbalizer/time.grm): no word for
    1:00-12:59, រសៀល 13-15, ល្ងាច 16-18, យប់ 19-23, អធ្រាត្រ 0."""
    if 13 <= h24 <= 15:
        return "រសៀល"
    if 16 <= h24 <= 18:
        return "ល្ងាច"
    if 19 <= h24 <= 23:
        return "យប់"
    if h24 == 0:
        return "អធ្រាត្រ"
    return ""


_D = "[0-9០-៩]"


class TimeNormalizer(BaseNormalizer):
    """TIME category normalizer."""

    category = "TIME"

    def __init__(self, period=False, midnight=None):
        # period=True converts 24h to 12h and appends ព្រឹក/ថ្ងៃត្រង់/រសៀល/ល្ងាច/យប់
        # period="google": Google's scheme (_period_google), 12h only when a word is added
        # midnight: word for hour 0 when period=True (Google: "អធ្រាត្រ"); default យប់
        self.period = period
        self.midnight = midnight
        self.pattern = re.compile(
            rf"(?:ម៉ោង\s*)?(?<![0-9០-៩])({_D}{{1,2}}):({_D}{{2}})(?::({_D}{{2}}))?(?![0-9០-៩])"
        )

    def expand(self, match: re.Match) -> str:
        hour = to_int(match.group(1))
        minute = to_int(match.group(2))
        sec = to_int(match.group(3)) if match.group(3) else None
        if not (0 <= hour <= 23 and 0 <= minute <= 59 and (sec is None or 0 <= sec <= 59)):
            return match.group(0)
        suffix = ""
        if self.period == "google":
            suffix = _period_google(hour)
        elif self.period:
            suffix = self.midnight if (hour == 0 and self.midnight) else _period(hour)
        if suffix:
            h12 = hour % 12
            hour = 12 if h12 == 0 else h12
        out = HOUR + read_int(hour)
        if minute:
            out += " " + read_int(minute) + MINUTE
        if sec:
            out += " " + read_int(sec) + SECOND
        return out + suffix
