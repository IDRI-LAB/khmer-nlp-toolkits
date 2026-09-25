"""ID: mixed letter+digit codes (AB12) spelled character by character."""

import re

from .base import BaseNormalizer
from ..utils.letter_names import letter_name
from ..utils.number_reader import read_int


def _is_latin_alpha(char: str) -> bool:
    return char.isascii() and char.isalpha()


class IdNormalizer(BaseNormalizer):
    """ID category normalizer."""

    category = "ID"
    pattern = re.compile(
        r"(?<![A-Za-z0-9០-៩])[A-Za-z0-9០-៩][A-Za-z0-9០-៩_\-]*(?![A-Za-z0-9០-៩])"
    )

    def expand(self, match: re.Match) -> str:
        token = match.group(0)
        has_letter = any(_is_latin_alpha(c) for c in token)
        has_digit = any(c.isdigit() for c in token)
        if not (has_letter and has_digit):
            return token

        out = []
        for char in token:
            if _is_latin_alpha(char):
                out.append(letter_name(char))
            elif char.isdigit():
                out.append(read_int(int(char)))
            # separators (- _ etc.) are skipped
        return " ".join(out)
