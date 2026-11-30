"""Base class for the extended (mostly Google-derived) rules."""

import re

from ..categories.base import BaseNormalizer


class ExtRule(BaseNormalizer):
    """A selectable rule.

    name        unique rule name used by KhmerNormalizer(rules=..., enable=...)
    category    semiotic class reported by .tag() (one of the 15 where possible)
    source      "google" = ported from Sodimana et al. (2018); "khmer_tn" = ours
    default     on in the "default" preset?
    """

    name = "ext"
    category = "EXT"
    source = "google"
    default = True
    description = ""

    def __init__(self):
        self._rules = []          # list of (compiled pattern, expand fn)

    def add(self, pattern, func, flags=0):
        """Register one (pattern, expand) pair; errors in `func` leave the text unchanged."""
        if isinstance(pattern, str):
            pattern = re.compile(pattern, flags)
        self._rules.append((pattern, self._safe(func)))

    def rules(self):
        return list(self._rules)

    def expand(self, match):     # not used: each pattern has its own fn
        return match.group(0)

    def normalize(self, text: str) -> str:
        """Standalone use: apply this rule only (same span logic as the pipeline)."""
        claimed = []
        for pattern, func in self._rules:
            for match in pattern.finditer(text):
                start, end = match.span()
                if start == end or any(start < ce and cs < end for cs, ce, _ in claimed):
                    continue
                rep = func(match)
                if rep != match.group(0):
                    claimed.append((start, end, rep))
        out, last = [], 0
        for start, end, rep in sorted(claimed):
            out += [text[last:start], rep]
            last = end
        return "".join(out + [text[last:]])
