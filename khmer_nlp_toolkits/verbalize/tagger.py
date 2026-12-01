"""Optional NER tagger: a spaCy model proposes spans and categories, the rules read them out.

The bundled model (``verbalize/model/ner-spacy``) is the spaCy NER model from
Rin et al., "A Hybrid Tag-and-Verbalize Framework for Khmer Text Normalization
in Text-to-Speech" (ACET 2026), https://github.com/RomNeedBoba/khmer-text-normalization
(see ``model/ner-spacy/MODEL_CARD.md``). It needs spaCy:
``pip install "spacy>=3.8.14,<3.9"`` (or ``pip install khmer_nlp_toolkits[ner]``).

    tn = KhmerNormalizer(tagger="spacy")                        # bundled model, rules first
    tn = KhmerNormalizer(tagger="spacy", tagger_mode="model_first")
    tn = KhmerNormalizer(tagger=NerTagger("path/to/my_model"))  # your own spaCy model
    tn = KhmerNormalizer(tagger=spacy.load(...))                # any loaded spaCy pipeline

Modes:
  * ``"rules_first"`` (default): the rules tag the text; the model only adds
    spans that no rule claimed. Never worse than the rules alone.
  * ``"model_first"``: the model's spans win and the rules fill the rest
    (the paper's hybrid setting).

Every model span is snapped to a match of a rule of the same category, and that
rule produces the spoken form, so slightly-off model boundaries still read well.
A model span that no rule of its category can confirm is dropped.
"""

from pathlib import Path

MODEL_DIR = Path(__file__).resolve().parent / "model" / "ner-spacy"
MODES = ("rules_first", "model_first")
_PAD = 12  # characters searched on each side of a model span when snapping


def load_spacy_model(path=MODEL_DIR):
    """Load a spaCy pipeline from `path` (default: the bundled model)."""
    try:
        import spacy  # pylint: disable=import-outside-toplevel,import-error
    except ImportError as err:  # pragma: no cover - depends on the environment
        raise ImportError(
            'the NER tagger needs spaCy: pip install "spacy>=3.8.14,<3.9" '
            "(or pip install khmer_nlp_toolkits[ner])"
        ) from err
    return spacy.load(str(path))


class NerTagger:
    """Wraps an NER model; `nlp` is any callable returning an object with `.ents`
    (start_char, end_char, label_), e.g. a loaded spaCy pipeline."""

    def __init__(self, nlp=None, pad: int = _PAD):
        if nlp is None or isinstance(nlp, (str, Path)):
            nlp = load_spacy_model(MODEL_DIR if nlp is None else nlp)
        self.nlp = nlp
        self.pad = pad

    @classmethod
    def make(cls, tagger):
        """None -> None; a NerTagger as is; "spacy" -> the bundled model;
        a path or a loaded pipeline -> wrapped in a NerTagger."""
        if tagger is None or isinstance(tagger, cls):
            return tagger
        return cls(None if isinstance(tagger, str) and tagger == "spacy" else tagger)

    def entities(self, text: str):
        """Raw model predictions: [(start, end, label), ...]."""
        return [(ent.start_char, ent.end_char, ent.label_) for ent in self.nlp(text).ents]

    def spans(self, text: str, rules) -> list:
        """Model spans snapped to rule matches: [(start, end, spoken, category), ...].

        `rules` is the normalizer's active rule list (in priority order); for each
        model span, the rules of the same category are searched around it and the
        best-overlapping match supplies the boundaries and the spoken form.
        """
        by_cat = {}
        for norm in rules:
            by_cat.setdefault(norm.category, []).extend(norm.rules())
        out = []
        for start, end, label in self.entities(text):
            snapped = self._snap(text, start, end, by_cat.get(label, []))
            if snapped is not None:
                out.append(snapped + (label,))
        return out

    def _snap(self, text, start, end, patterns):
        low, high = max(0, start - self.pad), min(len(text), end + self.pad)
        candidates = [
            ((min(match.end(), end) - max(match.start(), start), match.end() - match.start()), idx, match, expand)
            for idx, (pattern, expand) in enumerate(patterns)
            for match in pattern.finditer(text, low, high)
        ]
        candidates = [cand for cand in candidates if cand[0][0] > 0]
        if not candidates:
            return None
        # most overlap, then longest match, then the earliest (highest-priority) rule
        _, _, match, expand = max(candidates, key=lambda cand: (cand[0], -cand[1]))
        try:
            spoken = expand(match)
        except Exception:  # pylint: disable=broad-except
            return None
        if spoken == match.group(0):     # the rule declined (e.g. ID heuristic)
            return None
        return match.start(), match.end(), spoken
