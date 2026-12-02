"""EMAIL: spell local part and domain, @ -> អាត់, . -> ចុច."""

import re

from .base import BaseNormalizer
from ..utils.digits import khmer_to_arabic
from ..utils.letter_names import spell
from ..utils.number_reader import read_int

AT = "អាត់"
DOT = "ចុច"


class EmailNormalizer(BaseNormalizer):
    """EMAIL category normalizer."""

    category = "EMAIL"
    pattern = re.compile(
        r"(?<![A-Za-z0-9._%+\-])"
        r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"
        r"(?![A-Za-z0-9])"
    )
    _token = re.compile(r"[A-Za-z]+|[0-9០-៩]+|@|\.|.")

    def __init__(self, spell_local: bool = True, spell_domain: bool = True):
        self.spell_local = spell_local
        self.spell_domain = spell_domain

    def expand(self, match: re.Match) -> str:
        local, _, domain = match.group(0).partition("@")

        def render(part: str, do_spell: bool) -> str:
            out = []
            for tok in self._token.findall(part):
                if tok == ".":
                    out.append(DOT)
                elif re.fullmatch(r"[0-9០-៩]+", tok):
                    out.append(" ".join(read_int(int(c)) for c in khmer_to_arabic(tok)))
                elif re.fullmatch(r"[A-Za-z]+", tok):
                    out.append(spell(tok) if do_spell else tok)
                else:
                    out.append(tok)
            return " ".join(out)

        return render(local, self.spell_local) + " " + AT + " " + render(domain, self.spell_domain)
