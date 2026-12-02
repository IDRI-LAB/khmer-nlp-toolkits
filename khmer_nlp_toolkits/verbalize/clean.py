"""Stage 1 — CLEAN

Character-level cleanup that must run before tagging, so the category
regexes see well-formed input.

Covers:
  * Unicode NFC normalization
  * zero-width chars (ZWSP U+200B, ZWNJ U+200C, ZWJ U+200D, BOM U+FEFF)
  * NBSP and other space variants -> plain space
  * control characters
  * common lookalike / legacy substitutions (configurable map)
  * collapsed repeated Khmer diacritics (កាាាត់ -> កាត់, រយះះះ -> រយះ)
  * collapsed repeated punctuation (!!!?? -> !?)
  * whitespace deduplication

Invisible-character removal and (optional) Khmer encoding reordering reuse
the toolkit's own `text.remove_invisible_chars` and `text.khnormal`.
The toolkit's `text_cleaner` is NOT used: it pads numbers and punctuation
with spaces ("$25.50" -> "$ 25 . 50"), which breaks the category patterns,
and it collapses "..." which this pipeline keeps as an expressive pause.
"""

import re
import unicodedata

from khmer_nlp_toolkits.text.clean import remove_invisible_chars
from khmer_nlp_toolkits.utils.khnormal import khnormal

# space variants -> ASCII space
_SPACES = {
    "\u00a0": " ", "\u2000": " ", "\u2001": " ", "\u2002": " ",
    "\u2003": " ", "\u2004": " ", "\u2005": " ", "\u2006": " ",
    "\u2007": " ", "\u2008": " ", "\u2009": " ", "\u200a": " ",
    "\u202f": " ", "\u205f": " ", "\u3000": " ",
}

# frequent typo / legacy substitutions in real-world Khmer text
DEFAULT_REPLACEMENTS = {
    "ឲ្យ": "ឱ្យ",        # deprecated spelling of "to give / let"
    "\u17a4": "អា",       # deprecated independent vowel QAA
    "\u17a8": "ឧក",       # deprecated ligature QUK
    "\u17b2": "\u17b1",   # QOO TYPE TWO -> QOO TYPE ONE
    "\u17dd": "\u17d1",   # obsolete ATTHACAN -> VIRIAM
    "…": "។",             # ellipsis usually ends a sentence in web text
}

# Khmer diacritics / signs that are never legitimately doubled
_KH_DIACRITICS = (
    "\u17b6-\u17d3\u17dd"  # dependent vowels + signs (ា..៓ + ៝)
)

_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_REPEAT_DIACRITIC = re.compile(rf"([{_KH_DIACRITICS}])\1+")
_REPEAT_PUNCT = re.compile(r"([!?។៕៖,;:])\1+")
_MULTI_SPACE = re.compile(r"[ \t]{2,}")


class Cleaner:  # pylint: disable=too-few-public-methods
    """Character-level cleanup stage (see module docstring). Callable."""

    def __init__(
        self,
        remove_zero_width: bool = True,
        replacements: "dict[str, str] | None" = None,
        collapse_repeats: bool = True,
        use_khnormal: bool = False,
    ):
        self.remove_zero_width = remove_zero_width
        self.replacements = (
            dict(DEFAULT_REPLACEMENTS) if replacements is None else dict(replacements)
        )
        self.collapse_repeats = collapse_repeats

        self.use_khnormal = use_khnormal

    def clean(self, text: str) -> str:
        """Return `text` cleaned and whitespace-normalized."""
        text = unicodedata.normalize("NFC", text)
        text = _CTRL.sub("", text)

        if self.remove_zero_width:
            text = remove_invisible_chars(text)
        text = text.translate({ord(k): v for k, v in _SPACES.items()})

        for old, new in self.replacements.items():
            text = text.replace(old, new)

        if self.collapse_repeats:
            text = _REPEAT_DIACRITIC.sub(r"\1", text)
            text = _REPEAT_PUNCT.sub(r"\1", text)

        if self.use_khnormal:
            text = khnormal(text)

        text = _MULTI_SPACE.sub(" ", text)
        return text.strip()

    # allow use as a pipeline stage
    __call__ = clean
