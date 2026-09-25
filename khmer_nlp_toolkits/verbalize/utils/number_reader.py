"""Integer -> Khmer words.

Thin adapter over the toolkit's own number engine
(:func:`khmer_nlp_toolkits.number.num2text`), so the whole library reads
numbers one way. Only what num2text does not cover is added here:
negative values and digit-by-digit reading.
"""
from khmer_nlp_toolkits.number import num2text
from khmer_nlp_toolkits.number.number import ONE_DIGIT

from .digits import to_int, khmer_to_arabic

MINUS = "ដក"  # spoken "minus" prefix for negative values


def read_int(n: int) -> str:  # pylint: disable=invalid-name
    """Read a Python int as Khmer words (delegates to ``num2text``)."""
    if n < 0:
        return MINUS + num2text(-n)
    return num2text(n)


def read_cardinal(token) -> str:
    """Read a numeric token (str or int, Khmer or Arabic digits) as Khmer words."""
    return read_int(to_int(token))


def read_digits(token) -> str:
    """Read each digit of a token separately, in order.

    Used for the fractional part of a decimal, codes, etc. Leading zeros are
    preserved (0.05 != 0.5).

        read_digits("14")  -> "មួយបួន"
        read_digits("05")  -> "សូន្យប្រាំ"
    """
    digits = khmer_to_arabic(str(token))
    return "".join(ONE_DIGIT[ch] for ch in digits if "0" <= ch <= "9")
