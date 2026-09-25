"""Rule-based Khmer text normalization (verbalization) for TTS front-ends.

Pipeline: raw text -> CLEAN -> TAG + VERBALIZE -> REPEAT -> PAUSE -> SEGMENT.
"""
from .normalizer import KhmerNormalizer, DEFAULT_CATEGORIES
from .clean import Cleaner
from .segment import Segmenter

__all__ = ["KhmerNormalizer", "DEFAULT_CATEGORIES", "Cleaner", "Segmenter"]
