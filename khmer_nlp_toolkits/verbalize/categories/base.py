"""Abstract base class shared by every category normalizer."""

import re
from abc import ABC, abstractmethod


class BaseNormalizer(ABC):
    """One semiotic category: a regex (or several) plus an `expand` that verbalizes a match."""

    category: str = "BASE"
    pattern: "re.Pattern | None" = None

    @abstractmethod
    def expand(self, match: re.Match) -> str:
        """Return the spoken form for a single match."""
        raise NotImplementedError

    def rules(self):
        """(pattern, expand) pairs for span-based tagging.
        Categories with multiple patterns override this."""
        return [] if self.pattern is None else [(self.pattern, self.expand)]

    def normalize(self, text: str) -> str:
        """Apply this category alone to `text` (standalone use, no span resolution)."""
        if self.pattern is None:
            return text
        return self.pattern.sub(self._expand_safe, text)

    def _expand_safe(self, match: re.Match) -> str:
        return self._safe(self.expand)(match)

    @staticmethod
    def _safe(func):
        """Wrap an expander so any error leaves the matched text unchanged."""
        def wrap(match):
            try:
                return func(match)
            except Exception:  # pylint: disable=broad-except
                return match.group(0)
        return wrap

    def __repr__(self) -> str:  # pragma: no cover
        return f"<{self.__class__.__name__} category={self.category!r}>"
