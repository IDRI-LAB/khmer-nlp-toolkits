"""Khmer <-> Arabic digit conversion and numeric-token parsing."""

KHMER_DIGITS = "០១២៣៤៥៦៧៨៩"
ARABIC_DIGITS = "0123456789"

K2A = dict(zip(KHMER_DIGITS, ARABIC_DIGITS))
A2K = dict(zip(ARABIC_DIGITS, KHMER_DIGITS))

# Characters we silently strip when reading a number token.
_STRIP = {",", " ", "\u00a0", "\u200b", "_"}


def is_khmer_digit(char: str) -> bool:
    """True for a Khmer digit (០-៩)."""
    return char in K2A


def is_digit(char: str) -> bool:
    """True for either a Khmer or an Arabic digit."""
    return char in K2A or char in A2K


def khmer_to_arabic(text: str) -> str:
    """Replace any Khmer digits in `text` with Arabic digits, leave the rest."""
    return "".join(K2A.get(ch, ch) for ch in text)


def arabic_to_khmer(text: str) -> str:
    """Replace any Arabic digits in `text` with Khmer digits, leave the rest."""
    return "".join(A2K.get(ch, ch) for ch in text)


def to_int(value) -> int:
    """Parse a numeric token (Khmer or Arabic, with grouping marks) to int.

    Examples
    --------
    to_int("១២៣")   -> 123
    to_int("1,234") -> 1234
    to_int(42)      -> 42
    """
    if isinstance(value, int):
        return value
    digits = "".join(ch for ch in str(value) if ch not in _STRIP)
    return int(khmer_to_arabic(digits))
