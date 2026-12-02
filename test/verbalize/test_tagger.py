"""Tests for the optional NER tagger (a fake model; the real one only when spaCy is installed)."""
import re

import pytest

from khmer_nlp_toolkits.verbalize import KhmerNormalizer, NerTagger
from khmer_nlp_toolkits.verbalize.tagger import MODEL_DIR


class _Ent:  # pylint: disable=too-few-public-methods
    def __init__(self, start, end, label):
        self.start_char, self.end_char, self.label_ = start, end, label


class _Doc:  # pylint: disable=too-few-public-methods
    def __init__(self, ents):
        self.ents = ents


def fake_model(label):
    """A stand-in for a spaCy pipeline: tags everything after the first space as `label`."""
    def nlp(text):
        start = text.index(" ") + 1
        return _Doc([_Ent(start, len(text), label)])
    return nlp


def test_model_first_lets_the_model_choose_the_category():
    text = "ពី 10-20"
    rules = KhmerNormalizer(pause=False)
    model = KhmerNormalizer(pause=False, tagger=fake_model("CARDINAL"), tagger_mode="model_first")
    assert [span[3] for span in rules.tag(text)] == ["RANGE"]
    assert [span[3] for span in model.tag(text)] == ["CARDINAL", "CARDINAL"]
    assert model(text) == "ពី ដប់-ម្ភៃ"


def test_rules_first_keeps_the_rule_spans():
    text = "ពី 10-20"
    rules = KhmerNormalizer(pause=False)
    hybrid = KhmerNormalizer(pause=False, tagger=fake_model("CARDINAL"))
    assert hybrid.tagger_mode == "rules_first"
    assert hybrid.tag(text) == rules.tag(text)


def test_model_span_without_a_matching_rule_is_dropped():
    text = "ឆ្នាំ 2026"
    norm = KhmerNormalizer(pause=False, tagger=fake_model("EMAIL"), tagger_mode="model_first")
    assert norm.tag(text) == KhmerNormalizer(pause=False).tag(text)


def test_user_dictionary_wins_over_the_model():
    norm = KhmerNormalizer(pause=False, custom={"10-20": "ដប់ទៅម្ភៃ"},
                           tagger=fake_model("CARDINAL"), tagger_mode="model_first")
    assert norm("ពី 10-20") == "ពី ដប់ទៅម្ភៃ"


def test_tagger_object_and_entities():
    tagger = NerTagger(fake_model("TIME"))
    assert tagger.entities("ម៉ោង 5:30") == [(5, 9, "TIME")]
    norm = KhmerNormalizer(pause=False, tagger=tagger, tagger_mode="model_first")
    assert norm.tagger is tagger
    assert norm("ម៉ោង 5:30") == KhmerNormalizer(pause=False)("ម៉ោង 5:30") == "ម៉ោងប្រាំ សាមសិបនាទី"


def test_unknown_mode_is_an_error():
    with pytest.raises(ValueError, match="tagger_mode"):
        KhmerNormalizer(tagger=fake_model("TIME"), tagger_mode="model_only")


def test_snap_skips_rules_that_decline_or_crash():
    tagger = NerTagger(fake_model("X"))
    pattern = re.compile(r"\d+")

    def crash(_match):
        raise RuntimeError("boom")

    assert tagger._snap("ab 12", 3, 5, [(pattern, crash)]) is None  # pylint: disable=protected-access
    assert tagger._snap("ab 12", 3, 5, [(pattern, lambda m: m.group(0))]) is None  # pylint: disable=protected-access
    assert tagger._snap("ab 12", 0, 2, [(pattern, lambda m: "x")]) is None  # pylint: disable=protected-access
    assert tagger._snap("ab 12", 3, 5, [(pattern, lambda m: "x")]) == (3, 5, "x")  # pylint: disable=protected-access


def test_bundled_model_files_and_card():
    assert (MODEL_DIR / "meta.json").is_file()
    card = (MODEL_DIR / "MODEL_CARD.md").read_text(encoding="utf-8")
    assert "RomNeedBoba/khmer-text-normalization" in card
    assert "CC BY-NC 4.0" in card


def test_bundled_spacy_model():
    pytest.importorskip("spacy")
    norm = KhmerNormalizer(pause=False, tagger="spacy", tagger_mode="model_first")
    text = "ម៉ោង 8:30 តម្លៃ $25.50"
    labels = {label for _, _, label in norm.tagger.entities(text)}
    assert {"TIME", "MONEY"} <= labels
    assert norm(text) == KhmerNormalizer(pause=False)(text)
    path_norm = KhmerNormalizer(pause=False, tagger=MODEL_DIR)
    assert path_norm(text) == norm(text)
