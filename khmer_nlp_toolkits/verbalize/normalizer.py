"""Pipeline orchestrator.

    raw text -> CLEAN -> TAG+VERBALIZE (span-based) -> PAUSE -> SEGMENT

Tagging is span-based, NOT a destructive cascade: every category matches
against the SAME original text, candidate spans are resolved by priority
(most specific category wins on overlap), and all replacements are applied
in one pass. This fixes the cascade bugs where e.g. ORDINAL consumed the
day out of "ថ្ងៃទី 15/07/2026" before DATE could see it, or DECIMAL ate
"25.50" out of "$25.50" before MONEY ran.
"""

from . import rules as _rules
from .clean import Cleaner
from .segment import Segmenter
from .categories import (
    EmailNormalizer, TelephoneNormalizer, DateNormalizer, TimeNormalizer,
    DurationNormalizer, MoneyNormalizer, PercentNormalizer, MeasureNormalizer,
    FractionNormalizer, RangeNormalizer, DecimalNormalizer, OrdinalNormalizer,
    YearNormalizer, IdNormalizer, CardinalNormalizer, PauseNormalizer,
    RepeatNormalizer,
)

# The original 15 categories ("core" preset), most specific first.
# Kept for backward compatibility; the full ordered rule list is rules.REGISTRY.
DEFAULT_CATEGORIES = [
    EmailNormalizer,       # a@b.c must beat ID / CARDINAL
    TelephoneNormalizer,   # long digit runs, beats CARDINAL / RANGE
    DateNormalizer,        # 15/07/2026 beats FRACTION / ORDINAL / CARDINAL
    TimeNormalizer,        # 9:30 beats CARDINAL
    DurationNormalizer,    # 5 mins beats MEASURE("m") / CARDINAL
    MoneyNormalizer,       # $25.50 beats DECIMAL / CARDINAL
    PercentNormalizer,
    MeasureNormalizer,
    FractionNormalizer,    # 3/4 (after DATE so d/m/y wins)
    RangeNormalizer,       # 2020-2026 beats ID / CARDINAL
    DecimalNormalizer,
    OrdinalNormalizer,
    YearNormalizer,
    IdNormalizer,          # AB12 letter+digit codes
    CardinalNormalizer,    # catch-all, lowest priority
]


class KhmerNormalizer:
    """Full TTS text-normalization pipeline. Callable: ``KhmerNormalizer()(text)``."""

    def __init__(  # pylint: disable=too-many-arguments
        self,
        categories=None,
        cleaner: "Cleaner | None | bool" = True,
        pause: "PauseNormalizer | None | bool" = True,
        segmenter: "Segmenter | None | bool" = False,
        repeat: "RepeatNormalizer | None | bool" = True,
        decimal_convention: str = "web",
        rules="default",
        enable=(),
        disable=(),
        style: str = "khmer_tn",
        options: "dict | None" = None,
    ):
        """decimal_convention:
          "web"      -> "." decimal, "," thousands (dominant in Cambodian
                        web/social text; default)
          "official" -> "," decimal (ក្បៀស), "." thousands, per MoEYS
                        textbooks and the CLDR km locale

        Rule selection (see ``rules.py`` or ``rules_table()``):
          rules    preset name ("core", "default", "google", "all") or a list
                   of rule names / presets
          enable   extra rule names to switch on, e.g. ["acronym", "emoticon"]
          disable  rule names to switch off, e.g. ["url"]
          style    "khmer_tn" (default) or "google" (Sodimana et al. 2018
                   conventions: លើ, ទៅ, 12-hour time with period words, phone
                   numbers in groups, decimals read as numbers)
          options  per-rule keyword arguments, e.g.
                   {"telephone": {"grouping": "groups"}, "emoticon": {"mode": "read"}}
        categories  an explicit list of normalizer instances; when given, the
                   selection arguments are ignored.
        """
        if categories is None:
            self.rule_names = _rules.resolve(rules, enable, disable)
            categories = _rules.build(self.rule_names, style, options, decimal_convention)
        else:
            self.rule_names = [getattr(c, "name", c.category.lower()) for c in categories]
        self.categories = list(categories)
        self.repeat = RepeatNormalizer() if repeat is True else (repeat or None)

        self.cleaner = Cleaner() if cleaner is True else (cleaner or None)
        self.pause = PauseNormalizer() if pause is True else (pause or None)
        self.segmenter = Segmenter() if segmenter is True else (segmenter or None)

    # ------------------------------------------------------------------ #
    def tag(self, text: str):
        """Return resolved, non-overlapping spans:
        [(start, end, replacement, category), ...] sorted by start."""
        claimed: "list[tuple[int, int, str, str]]" = []

        def overlaps(start: int, end: int) -> bool:
            return any(start < c_end and c_start < end for c_start, c_end, _, _ in claimed)

        for norm in self.categories:                       # priority order
            for pattern, expand in norm.rules():
                for match in pattern.finditer(text):
                    start, end = match.span()
                    if start == end or overlaps(start, end):
                        continue
                    try:
                        rep = expand(match)
                    except Exception:  # pylint: disable=broad-except
                        continue  # a rule that crashes simply declines
                    if rep == match.group(0):                  # declined (e.g. ID)
                        continue
                    claimed.append((start, end, rep, norm.category))
        return sorted(claimed)

    def verbalize(self, text: str) -> str:
        """Replace every tagged span with its spoken form (no clean/pause/segment)."""
        out, last = [], 0
        for start, end, rep, _ in self.tag(text):
            # extension rules may pad a replacement with spaces (symbols,
            # acronyms, emoticons); drop padding next to existing space/edge
            if rep[:1] == " " and (start == 0 or text[start - 1].isspace()):
                rep = rep.lstrip(" ")
            if rep[-1:] == " " and (end == len(text) or text[end].isspace()):
                rep = rep.rstrip(" ")
            out.append(text[last:start])
            out.append(rep)
            last = end
        out.append(text[last:])
        return "".join(out)

    # ------------------------------------------------------------------ #
    def normalize(self, text: str) -> str:
        """Run the whole pipeline on `text`."""
        if self.cleaner is not None:
            text = self.cleaner(text)                      # 1 CLEAN
        text = self.verbalize(text)                        # 2 TAG + 3 VERBALIZE
        if self.repeat is not None:
            text = self.repeat.normalize(text)             # ៗ duplication
        if self.pause is not None:
            text = self.pause.normalize(text)              # pauses / SSML
        if self.segmenter is not None:
            text = self.segmenter(text)                    # 4 SEGMENT
        return text

    __call__ = normalize
