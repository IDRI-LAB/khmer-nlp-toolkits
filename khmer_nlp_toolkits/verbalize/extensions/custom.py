"""CUSTOM: a user dictionary of written forms and how to say them.

Users add their own abbreviations, names, codes or any special case, and
these entries win over every built-in rule::

    KhmerNormalizer(custom={"ស.ភ.ក.": "សហព័ន្ធភាពការងារ",
                            "CADT": "បណ្ឌិត្យសភាបច្ចេកវិទ្យាឌីជីថលកម្ពុជា",
                            "COVID-19": "កូវីដដប់ប្រាំបួន"})
    KhmerNormalizer(custom="my_abbreviations.tsv")

Entries can be a dict, a list of (written, spoken) pairs, or a file:
  * ``.tsv`` / ``.txt``: one entry per line, ``written<TAB>spoken``;
    blank lines and lines starting with ``#`` are skipped
  * ``.csv``: ``written,spoken`` (the spoken part may contain commas)
  * ``.json``: an object ``{"written": "spoken", ...}``

Each written form must be unique inside one dictionary: the same written form
with two different spoken forms is an error that names both entries (an exact
repeat is ignored). When an abbreviation means different things in different
documents, put each meaning in its own context dictionary instead
(``KhmerNormalizer(custom_contexts=...)`` and ``tn(text, context="...")``).

Matching:
  * the longest entry wins when entries overlap ("ក.ម.ក." before "ក.ម.")
  * an entry that starts or ends with a Latin letter or digit only matches a
    whole token: "CADT" does not match inside "CADTX" or "MyCADT"
  * an entry that starts or ends in Khmer script matches wherever it appears,
    because Khmer is written without spaces; prefer entries with dots or other
    marks ("គ.ជ.ប.") over bare letters that also occur inside words
  * ``case_sensitive=False`` makes Latin entries match in any letter case
"""

import json
import re
from pathlib import Path

from .base import ExtRule

_EDGE = "A-Za-z0-9"


def load_custom(source) -> dict:
    """Read user entries from a dict, a list of pairs, or a .tsv/.txt/.csv/.json file path.

    Raises ValueError when one written form is given two different spoken forms.
    """
    if source is None:
        return {}
    if isinstance(source, dict):
        triples = [(w, s, f"key {w!r}") for w, s in source.items()]
    elif isinstance(source, (str, Path)):
        triples = _read_file(Path(source))
    else:
        triples = []
        for num, item in enumerate(source, 1):
            item = tuple(item)
            if len(item) != 2:
                raise ValueError(f"custom entry must be (written, spoken), got {item!r}")
            triples.append((item[0], item[1], f"item {num}"))
    table, where = {}, {}
    for written, spoken, place in triples:
        if not isinstance(written, str) or not isinstance(spoken, str) or not written.strip():
            raise ValueError(f"custom entry must be two strings with a non-empty written form ({place})")
        written, spoken = written.strip(), spoken.strip()
        if written in table and table[written] != spoken:
            raise ValueError(
                f"duplicate abbreviation {written!r}: {table[written]!r} ({where[written]}) "
                f"and {spoken!r} ({place}). Keep one, or put the other meaning in a context dictionary."
            )
        table[written], where[written] = spoken, place
    return table


def _read_file(path: Path):
    if not path.is_file():
        raise FileNotFoundError(f"custom dictionary not found: {path}")
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError(f"{path}: a JSON custom dictionary must be an object of written -> spoken")
        return [(w, s, f"{path.name}, key {w!r}") for w, s in data.items()]
    sep = "," if path.suffix.lower() == ".csv" else "\t"
    triples = []
    for num, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if sep not in line:
            raise ValueError(f"{path}:{num}: expected 'written{sep!r}spoken', got {line!r}")
        written, spoken = line.split(sep, 1)
        triples.append((written, spoken, f"{path.name} line {num}"))
    return triples


class CustomNormalizer(ExtRule):
    """User dictionary: written form -> spoken form, applied before every built-in rule."""

    name = "custom"
    category = "CUSTOM"
    source = "user"
    default = False
    description = "user dictionary (abbreviations, names, codes); always runs first"

    def __init__(self, entries=None, case_sensitive: bool = True, key_cleaner=None):
        super().__init__()
        self.case_sensitive = case_sensitive
        self.key_cleaner = key_cleaner
        self.table = {}
        self.add_entries(load_custom(entries))

    def _key(self, written: str) -> str:
        if self.key_cleaner is not None:
            written = self.key_cleaner(written)
        return written if self.case_sensitive else written.casefold()

    def add_entries(self, entries, replace: bool = False) -> None:
        """Add entries (same input forms as the constructor) and rebuild the matcher.

        A written form that is already in the dictionary with a different spoken
        form raises ValueError, unless ``replace=True``. Nothing is added when
        any entry conflicts.
        """
        new = dict(self.table)
        origin = {}
        for written, spoken in load_custom(entries).items():
            key = self._key(written)
            if not key:
                continue
            if key in new and new[key] != spoken and not replace:
                first = origin.get(key, "already in this dictionary")
                raise ValueError(
                    f"duplicate abbreviation {written!r}: {new[key]!r} ({first}) and {spoken!r}. "
                    "Use replace=True to change it, or put this meaning in a context dictionary."
                )
            new[key] = spoken
            origin[key] = f"from {written!r}"
        self.table = new
        self._rebuild()

    def add_entry(self, written: str, spoken: str, replace: bool = False) -> None:
        """Add one entry (``replace=True`` to change an existing one)."""
        self.add_entries({written: spoken}, replace=replace)

    def _rebuild(self) -> None:
        self._rules = []
        if not self.table:
            return
        alts = []
        for key in sorted(self.table, key=len, reverse=True):
            pat = re.escape(key)
            if re.match(f"[{_EDGE}]", key):
                pat = f"(?<![{_EDGE}])" + pat
            if re.search(f"[{_EDGE}]$", key):
                pat += f"(?![{_EDGE}])"
            alts.append(pat)
        flags = 0 if self.case_sensitive else re.IGNORECASE
        self.add("|".join(alts), self._expand, flags)

    def _expand(self, match):
        found = match.group(0)
        return self.table[found if self.case_sensitive else found.casefold()]

    def __len__(self) -> int:
        return len(self.table)
