"""REPEAT — the Khmer repetition sign ៗ (U+17D7).

ផ្សេងៗ must be spoken as ផ្សេង ផ្សេង. The sign repeats the PRECEDING word,
so the Khmer run before ៗ is word-segmented with the toolkit's own
:func:`khmer_nlp_toolkits.text.word_segment` and its last word is repeated.

Runs as a full-text pass after verbalization, before PAUSE/SEGMENT.
"""

import re

from khmer_nlp_toolkits.text.segmentation import word_segment

from .base import BaseNormalizer

_KH_RUN = re.compile(r"([\u1780-\u17d3\u17dc\u17dd]+)\s*ៗ")


class RepeatNormalizer(BaseNormalizer):
    """REPEAT category normalizer."""

    category = "REPEAT"
    pattern = _KH_RUN

    def __init__(self, word_type: str = "com"):
        self.word_type = word_type

    def expand(self, match: re.Match) -> str:
        run = match.group(1)
        words = [w for w in word_segment(run, word_type=self.word_type, rt_type="list") if w.strip()]
        return run + " " + (words[-1] if words else run)

    def normalize(self, text: str) -> str:
        """Expand every ៗ, repeatedly, until none remain."""
        # iterate: ចម្រុះៗៗ -> repeated twice
        prev = None
        while prev != text:
            prev = text
            text = self.pattern.sub(self._expand_safe, text, count=0)
            if "ៗ" not in text:
                break
        return text
