"""Stage 4 — SEGMENT

Word segmentation for the acoustic-model input. Runs LAST, after
verbalization, because verbalization changes the text.

Khmer runs are split with the toolkit's own word segmenter
(:func:`khmer_nlp_toolkits.text.word_segment`); SSML tags, Latin runs,
digit runs and punctuation are split around it.

Backends:
  * "com"   — compound-word level (khmer-nltk), default
  * "mor"   — morpheme level (toolkit's CRF morpheme model)
  * "regex" — script-run splitter only: separates Khmer runs from
              Latin/digit runs and punctuation, no boundaries inside a
              Khmer run
  * "none"  — pass-through
"""

import re

from khmer_nlp_toolkits.text.segmentation import word_segment

_RUN = re.compile(
    r"[\u1780-\u17ff]+"      # Khmer run
    r"|[A-Za-z]+"            # Latin run
    r"|[0-9]+"               # digit run (should be rare after verbalization)
    r"|<[^>]+>"              # SSML tags from PauseNormalizer, kept intact
    r"|[^\s\u1780-\u17ffA-Za-z0-9<]"  # single punctuation char
)


class Segmenter:  # pylint: disable=too-few-public-methods
    """Word-segmentation stage (see module docstring). Callable."""

    def __init__(self, backend: str = "com", separator: str = " "):
        if backend not in ("com", "mor", "regex", "none"):
            raise ValueError(f"Unknown segmenter backend: {backend!r}")
        self.backend = backend
        self.separator = separator

    def segment(self, text: str) -> str:
        """Return `text` with tokens joined by `self.separator`."""
        if self.backend == "none":
            return text

        out_tokens: "list[str]" = []
        # protect SSML tags (they may contain spaces), segment the rest
        for chunk in re.split(r"(<[^>]+>)", text):
            if chunk.startswith("<") and chunk.endswith(">"):
                out_tokens.append(chunk)               # SSML tag, kept intact
                continue
            for part in chunk.split():
                for run in _RUN.findall(part):
                    if self.backend in ("com", "mor") and re.match(r"[\u1780-\u17ff]", run):
                        out_tokens.extend(word_segment(run, word_type=self.backend, rt_type="list"))
                    else:
                        out_tokens.append(run)
        return self.separator.join(t for t in out_tokens if t)

    __call__ = segment
