"""Rule-based Khmer text normalization (verbalization) for TTS front-ends.

Pipeline: raw text -> CLEAN -> TAG + VERBALIZE -> REPEAT -> PAUSE -> SEGMENT.
Rules: the 15 core categories plus extensions ported from Google's Khmer
text-normalization grammars (see ``rules_table()`` and ``lexicon/NOTICE``).
"""
from .normalizer import KhmerNormalizer, DEFAULT_CATEGORIES
from .clean import Cleaner
from .segment import Segmenter
from .rules import rules_table, REGISTRY, PRESETS, STYLES
from .tagger import NerTagger

__all__ = ["KhmerNormalizer", "DEFAULT_CATEGORIES", "Cleaner", "Segmenter",
           "rules_table", "REGISTRY", "PRESETS", "STYLES", "NerTagger"]
