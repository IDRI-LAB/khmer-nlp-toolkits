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
from .extensions.custom import CustomNormalizer
from .tagger import NerTagger, MODES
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
        custom=None,
        custom_contexts: "dict | None" = None,
        tagger=None,
        tagger_mode: str = "rules_first",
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

        custom     your own dictionary of written -> spoken forms (abbreviations,
                   names, codes ...). A dict, a list of (written, spoken) pairs,
                   a .tsv / .csv / .json file path, or a CustomNormalizer. These
                   entries win over every built-in rule and are always on.
                   Add more later with ``add_custom()``. Each written form must
                   be unique: two different meanings for one form raise ValueError.
        custom_contexts  named dictionaries that are only used when asked for,
                   for abbreviations that mean different things in different
                   documents: {"medical": {"Dr.": "វេជ្ជបណ្ឌិត"},
                   "academic": {"Dr.": "បណ្ឌិត"}}, then
                   ``tn(text, context="medical")``. A context's entries win over
                   the always-on ``custom`` entries for that call.

        tagger     optional NER model that proposes spans (needs spaCy):
                   "spacy" = the bundled model from Rin et al. (ACET 2026), a
                   path to your own spaCy model, a loaded spaCy pipeline, or a
                   ``NerTagger``. Off by default.
        tagger_mode  "rules_first" (default; the model only adds spans no rule
                   claimed) or "model_first" (the model's spans win, as in the
                   paper's hybrid). User dictionaries always win over both.
        """
        if categories is None:
            self.rule_names = _rules.resolve(rules, enable, disable)
            categories = _rules.build(self.rule_names, style, options, decimal_convention)
        else:
            self.rule_names = [getattr(c, "name", c.category.lower()) for c in categories]
        self.categories = list(categories)
        self.repeat = RepeatNormalizer() if repeat is True else (repeat or None)

        self.cleaner = Cleaner() if cleaner is True else (cleaner or None)
        if tagger_mode not in MODES:
            raise ValueError(f"tagger_mode must be one of {MODES}, got {tagger_mode!r}")
        self.tagger_mode = tagger_mode
        self.tagger = NerTagger.make(tagger)
        self.custom = None
        self.custom_contexts = {}
        if custom is not None:
            self.add_custom(custom)
        self._add_contexts(custom_contexts or {})
        self.pause = PauseNormalizer() if pause is True else (pause or None)
        self.segmenter = Segmenter() if segmenter is True else (segmenter or None)

    def _add_contexts(self, contexts: dict) -> None:
        for name, entries in contexts.items():
            self.add_custom(entries, context=name)

    def add_custom(self, written, spoken: "str | None" = None, context: "str | None" = None,
                   replace: bool = False) -> None:
        """Add user dictionary entries, which win over every built-in rule.

        add_custom("CADT", "បណ្ឌិត្យសភាបច្ចេកវិទ្យាឌីជីថលកម្ពុជា")   # one entry
        add_custom({"ស.ភ.ក.": "...", "Dr.": "វេជ្ជបណ្ឌិត"})         # a dict
        add_custom("my_abbreviations.tsv")                          # a file
        add_custom({"Dr.": "បណ្ឌិត"}, context="academic")           # only for tn(text, context="academic")

        A written form already in the same dictionary with a different spoken
        form raises ValueError, unless ``replace=True``.
        """
        if isinstance(written, CustomNormalizer):
            if context is None:
                self.custom = written
                self.rule_names = ["custom"] + [n for n in self.rule_names if n != "custom"]
            else:
                self.custom_contexts[context] = written
            return
        target = self.custom if context is None else self.custom_contexts.get(context)
        if target is None:
            target = CustomNormalizer(key_cleaner=self.cleaner)
            if context is None:
                self.custom = target
                self.rule_names = ["custom"] + self.rule_names
            else:
                self.custom_contexts[context] = target
        if spoken is not None:
            target.add_entry(written, spoken, replace=replace)
        else:
            target.add_entries(written, replace=replace)

    def _active(self, context):
        """(user dictionaries, built-in rules) for one call: context dictionary first, then the global one."""
        extra = []
        if context is not None:
            if context not in self.custom_contexts:
                known = ", ".join(sorted(self.custom_contexts)) or "none"
                raise ValueError(f"unknown context {context!r}; available: {known}")
            extra.append(self.custom_contexts[context])
        if self.custom is not None:
            extra.append(self.custom)
        return extra, self.categories

    # ------------------------------------------------------------------ #
    def tag(self, text: str, context: "str | None" = None):
        """Return resolved, non-overlapping spans:
        [(start, end, replacement, category), ...] sorted by start.
        ``context`` names a dictionary from ``custom_contexts`` to use as well."""
        claimed: "list[tuple[int, int, str, str]]" = []

        def overlaps(start: int, end: int) -> bool:
            return any(start < c_end and c_start < end for c_start, c_end, _, _ in claimed)

        def claim(spans) -> None:
            for span in spans:
                if not overlaps(span[0], span[1]):
                    claimed.append(span)

        dictionaries, rules = self._active(context)
        self._run_rules(text, dictionaries, overlaps, claimed)   # user dictionaries always win
        if self.tagger is not None and self.tagger_mode == "model_first":
            claim(self.tagger.spans(text, rules))
        self._run_rules(text, rules, overlaps, claimed)          # priority order
        if self.tagger is not None and self.tagger_mode == "rules_first":
            claim(self.tagger.spans(text, rules))
        return sorted(claimed)

    @staticmethod
    def _run_rules(text, norms, overlaps, claimed) -> None:
        for norm in norms:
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

    def verbalize(self, text: str, context: "str | None" = None) -> str:
        """Replace every tagged span with its spoken form (no clean/pause/segment)."""
        out, last = [], 0
        for start, end, rep, _ in self.tag(text, context):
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
    def normalize(self, text: str, context: "str | None" = None) -> str:
        """Run the whole pipeline on `text`."""
        if self.cleaner is not None:
            text = self.cleaner(text)                      # 1 CLEAN
        text = self.verbalize(text, context)               # 2 TAG + 3 VERBALIZE
        if self.repeat is not None:
            text = self.repeat.normalize(text)             # ៗ duplication
        if self.pause is not None:
            text = self.pause.normalize(text)              # pauses / SSML
        if self.segmenter is not None:
            text = self.segmenter(text)                    # 4 SEGMENT
        return text

    __call__ = normalize
