# Portions of this file are adapted from Google's Khmer text-normalization
# grammars (https://github.com/google/language-resources, km/textnorm/),
# Copyright 2018 Google LLC, licensed under the Apache License, Version 2.0
# (see khmer_nlp_toolkits/verbalize/lexicon/LICENSE-APACHE-2.0 and .../lexicon/NOTICE).
# Modified (khmer_tn, now khmer_nlp_toolkits.verbalize): the Thrax/FST rules and word lists were re-implemented
# in Python; changes from the original are described in the docstring below.
"""Non-numeric extensions — Google's electronic.grm, verbatim.tsv, lseq.grm,
emoticons.tsv and address.grm.

URL           www.google.com, https://cadt.edu.kh/news  (spoken letter by letter,
              with a small word list: com, google, facebook, youtube …);
              IPv4 192.168.1.1
HASHTAG       #Cambodia2026 -> Cambodia ពីរពាន់ម្ភៃប្រាំមួយ  (or "ទ្រុងជ្រូក …")
MATH_SYMBOLS  2 + 2 = 4, 5 × 3, 10 ÷ 2, ±5, ~10, √9 (only next to numbers)
SYMBOLS       & © ™ ® ∞ and Greek letters α β π … anywhere
ADDRESS       St. 271 -> ផ្លូវលេខ…, No. 5 -> លេខ…, #12 -> លេខ…
ACRONYM       គ.ជ.ប. -> គ ជ ប;  whitelisted គជប;  CADT -> ស៊ី អេ ឌី ធី;  ASEAN -> អាស៊ាន
EMOTICON      :) ;-) ☺ and emoji: removed (default) or read (មុខញញឹម)
"""

import re

from .base import ExtRule
from ..lexicon import google_km as L
from ..utils.amount import space_digits, compile_alts
from ..utils.letter_names import spell
from ..utils.number_reader import read_int

_KH = "ក-៿"
_TLD = (r"com|org|net|edu|gov|info|io|co|asia|biz|kh|me|app|dev|tv|xyz|ai|"
        r"uk|us|jp|cn|th|vn|sg|my|la|mm|fr|de|au")


class UrlNormalizer(ExtRule):
    """Web addresses (www.google.com, https://cadt.edu.kh/news) spoken piece by piece."""

    name = "url"
    category = "URL"
    description = "web addresses (www.google.com, https://cadt.edu.kh/news) spoken piece by piece"

    def __init__(self, read_protocol: bool = False, dot_word: str = L.URL_DOT,
                 spell_words: bool = True):
        super().__init__()
        self.read_protocol = read_protocol
        self.dot_word = dot_word
        self.spell_words = spell_words
        path = r"(?:[/?#][^\s\"'<>]*[^\s\"'<>.,!?;:)\]។៕])?/?"
        # IPv4 address: 192.168.1.1 -> មួយរយកៅសិបពីរ ចុច មួយរយហុកសិបប្រាំបី ចុច …
        self.add(r"(?<![0-9.])(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9.])", self._ipv4)
        self.add(r"(?<![A-Za-z0-9@._\-])(?P<p>https?://)[^\s\"'<>]*[^\s\"'<>.,!?;:)\]។៕]", self._expand)
        self.add(rf"(?<![A-Za-z0-9@._\-])(?:www\.)?[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*"
                 rf"\.(?:{_TLD})(?::[0-9]+)?{path}(?![A-Za-z0-9\-@])", self._expand,
                 re.IGNORECASE)

    def _ipv4(self, match):
        parts = match.group(0).split(".")
        if any(int(p) > 255 for p in parts):
            raise ValueError("not an IPv4 address")
        return f" {self.dot_word} ".join(read_int(int(p)) for p in parts)

    def _word(self, word: str) -> str:
        low = word.lower()
        if low == "www":
            return L.WWW
        if low in L.URL_WORDS:
            return L.URL_WORDS[low]
        if word.isdigit():
            return space_digits(word)
        return spell(word) if self.spell_words else word

    def _expand(self, match):
        raw = match.group(0)
        out = []
        proto = re.match(r"(https?)://", raw, re.IGNORECASE)
        if proto:
            if self.read_protocol:
                out += [spell(proto.group(1)), L.URL_COLON, L.URL_SLASH, L.URL_SLASH]
            raw = raw[proto.end():]
        for tok in re.findall(r"[A-Za-z]+|[0-9]+|.", raw):
            if tok == ".":
                out.append(self.dot_word)
            elif tok == "/":
                out.append(L.URL_SLASH)
            elif tok == "-":
                out.append(L.URL_HYPHEN)
            elif tok == "_":
                out.append(L.URL_UNDERSCORE)
            elif tok == ":":
                out.append(L.URL_COLON)
            elif tok.isalnum():
                out.append(self._word(tok))
            # other characters (? = & % #) are not spoken
        return " ".join(out)


class HashtagNormalizer(ExtRule):
    """#tags: drop the # (default) or read it (mode='read' -> ទ្រុងជ្រូក …)."""

    name = "hashtag"
    category = "HASHTAG"
    default = False
    description = "#tags: drop the # (default) or read it (mode='read' -> ទ្រុងជ្រូក …)"

    def __init__(self, mode: str = "drop"):
        super().__init__()
        if mode not in ("drop", "read"):
            raise ValueError(mode)
        self.mode = mode
        self.add(rf"(?<![A-Za-z0-9{_KH}&#])#(?P<t>[A-Za-z{_KH}][A-Za-z0-9_{_KH}]*)", self._expand)

    def _expand(self, match):
        parts = []
        for tok in re.findall(rf"[{_KH}]+|[A-Z]?[a-z]+|[A-Z]+(?![a-z])|[0-9]+", match.group("t")):
            parts.append(read_int(int(tok)) if tok.isdigit() else tok)
        body = " ".join(parts)
        return (L.HASH_WORD + " " + body) if self.mode == "read" else body


class MathSymbolNormalizer(ExtRule):
    """+ × ÷ = < > between numbers; ± ~ ≈ √ before a number."""

    name = "math_symbols"
    category = "SYMBOL"
    description = "+ × ÷ = < > between numbers; ± ~ ≈ √ before a number"

    def __init__(self):
        super().__init__()
        ops = "".join(re.escape(c) for c in L.MATH_SYMBOLS)
        pre = "".join(re.escape(c) for c in L.PREFIX_SYMBOLS)
        self.add(rf"(?<=[0-9០-៩])(?P<a>\s*)(?P<op>[{ops}])(?P<b>\s*)(?=[0-9០-៩])", self._binary)
        self.add(rf"(?<![0-9០-៩])(?P<op>[{pre}])(?P<b>\s?)(?=[0-9០-៩])", self._prefix)

    @staticmethod
    def _binary(match):
        return match.group("a") + L.MATH_SYMBOLS[match.group("op")] + match.group("b")

    @staticmethod
    def _prefix(match):
        return L.PREFIX_SYMBOLS[match.group("op")] + match.group("b")


class SymbolNormalizer(ExtRule):
    """& © ™ ® ∞ and Greek letters (α β π …) read as words."""

    name = "symbols"
    category = "SYMBOL"
    default = False
    description = "& © ™ ® ∞ and Greek letters (α β π …) read as words"

    def __init__(self):
        super().__init__()
        table = dict(L.SYMBOLS)
        table.update(L.GREEK)
        self.table = table
        self.add(rf"\s*(?:{compile_alts(table).pattern})\s*", self._expand)

    def _expand(self, match):
        return " " + self.table[match.group(0).strip()] + " "


class AddressNormalizer(ExtRule):
    """St. 271 -> ផ្លូវលេខ…, No. 5 / #12 -> លេខ…, Blvd -> មហាវិថី."""

    name = "address"
    category = "ADDRESS"
    description = "St. 271 -> ផ្លូវលេខ…, No. 5 / #12 -> លេខ…, Blvd -> មហាវិថី"

    def __init__(self):
        super().__init__()
        nxt = r"(?=[0-9០-៩])"
        self.add(rf"(?<![A-Za-z])St\.?\s?{nxt}", lambda match: "ផ្លូវលេខ")
        self.add(rf"(?<![A-Za-z])(?:No|N°|Nº)\.?\s?{nxt}", lambda match: "លេខ")
        self.add(rf"(?<![A-Za-z0-9{_KH}])#{nxt}", lambda match: "លេខ")
        self.add(r"(?<![A-Za-z])Blvd\.?(?![A-Za-z])", lambda match: "មហាវិថី")


_CONS = "[ក-អ]"
_CLUSTER = rf"(?:{_CONS}(?:្{_CONS})?)"


def _split_khmer_letters(raw: str) -> str:
    return " ".join(re.findall(_CLUSTER, raw))


class AcronymNormalizer(ExtRule):
    """Letter-by-letter acronyms: គ.ជ.ប. -> គ ជ ប, គជប, CADT -> ស៊ី អេ ឌី ធី (ASEAN, UNESCO read as words)."""

    name = "acronym"
    category = "LETTERS"
    default = False
    description = "letter-by-letter acronyms: គ.ជ.ប. -> គ ជ ប, គជប, CADT -> ស៊ី អេ ឌី ធី (ASEAN, UNESCO read as words)"

    def __init__(self, latin: bool = True, whitelist: bool = True):
        super().__init__()
        # Khmer with dots: 2+ groups of 1-3 consonants/clusters + "."
        self.add(rf"(?<![{_KH}.]){_CLUSTER}{{1,3}}\s?\.(?:\s?{_CLUSTER}{{1,3}}\s?\.)+", self._khmer)
        if whitelist:
            wlist = compile_alts(L.ACRONYM_WHITELIST).pattern
            self.add(rf"(?<![{_KH}])(?:{wlist})(?![{_KH}])", self._khmer)
        if latin:
            self.add(r"(?<![A-Za-z0-9.])(?:[A-Z]\.){2,}(?![A-Za-z0-9])", self._latin)
            self.add(r"(?<![A-Za-z0-9])[A-Z]{2,6}(?![A-Za-z0-9])", self._latin)

    @staticmethod
    def _khmer(match):
        return " " + _split_khmer_letters(match.group(0).replace(".", "")) + " "

    @staticmethod
    def _latin(match):
        raw = match.group(0).replace(".", "")
        if raw in L.ACRONYM_AS_WORD:
            return L.ACRONYM_AS_WORD[raw]
        return spell(raw)


_EMOJI = ("[\U0001F300-\U0001FAFF\U0001F600-\U0001F64F\U0001F1E6-\U0001F1FF"
          "\u2600-\u27BF\u2B50\u2B55\uFE0F\u200D]+")


class EmoticonNormalizer(ExtRule):
    """Emoticons :) ;-) ☺ and emoji: removed (mode='strip') or read (mode='read' -> មុខញញឹម)."""

    name = "emoticon"
    category = "EMOTICON"
    default = False
    description = "emoticons :) ;-) ☺ and emoji: removed (mode='strip') or read (mode='read' -> មុខញញឹម)"

    def __init__(self, mode: str = "strip"):
        super().__init__()
        if mode not in ("strip", "read"):
            raise ValueError(mode)
        self.mode = mode
        emo = compile_alts(L.EMOTICONS).pattern
        self.add(rf"(?:^|\s+)(?:{emo})(?=\s|$|[។៕!?.,])", self._emoticon)
        self.add(rf"\s*{_EMOJI}", self._emoji)

    def _emoticon(self, match):
        if self.mode == "read":
            return " " + L.EMOTICONS[match.group(0).strip()] + " "
        return " "

    @staticmethod
    def _emoji(match):
        # emoji have no agreed Khmer reading: always removed
        return " " if match.group(0)[:1].isspace() else ""
