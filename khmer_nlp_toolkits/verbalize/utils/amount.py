"""Shared amount reading for the extended (Google-derived) rules.

An "amount" is an integer or decimal written with Arabic or Khmer digits and
optional "," thousands grouping, e.g. 5 / 1,250 / 3.75 / ១២.៥.
"""

import re

from .digits import khmer_to_arabic
from .number_reader import read_int, read_digits

POINT = "ក្បៀស"

DIGIT = "[0-9០-៩]"
# integer or decimal, "," thousands
AMOUNT = rf"{DIGIT}+(?:,{DIGIT}{{3}})*(?:\.{DIGIT}+)?"


def read_fraction(frac: str, mode: str = "digits") -> str:
    """Read the part after the decimal point.

    mode="digits" (default):           25 -> ពីរប្រាំ,  05 -> សូន្យប្រាំ
    mode="number" (Google convention): 25 -> ម្ភៃប្រាំ, 05 -> សូន្យប្រាំ
        leading zeros are read one by one, the rest as a cardinal.
    """
    frac = khmer_to_arabic(frac)
    if mode == "digits":
        return read_digits(frac)
    zeros = len(frac) - len(frac.lstrip("0"))
    rest = frac[zeros:]
    return read_digits("0" * zeros) + (read_int(int(rest)) if rest else "")


def split_amount(amount: str):
    """'1,250.75' -> (1250, '75');  '5' -> (5, '')."""
    plain = khmer_to_arabic(amount).replace(",", "")
    whole_s, _, frac_s = plain.partition(".")
    return (int(whole_s) if whole_s else 0), frac_s


def read_amount(amount: str, mode: str = "digits") -> str:
    """Read an integer or decimal amount as Khmer words."""
    whole, frac = split_amount(amount)
    return read_int(whole) + ((POINT + read_fraction(frac, mode)) if frac else "")


def space_digits(token: str) -> str:
    """Read each digit separately, space-separated: '007' -> 'សូន្យ សូន្យ ប្រាំពីរ'."""
    return " ".join(read_digits(ch) for ch in khmer_to_arabic(token) if ch.isdigit())


def compile_alts(words, flags=0):
    """Regex alternation of literal words, longest first."""
    return re.compile(
        "|".join(re.escape(w) for w in sorted(set(words), key=len, reverse=True)), flags
    )
