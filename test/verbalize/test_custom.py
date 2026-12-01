"""Tests for the user dictionary (custom abbreviations / special cases)."""
import json

import pytest

from khmer_nlp_toolkits.verbalize import KhmerNormalizer
from khmer_nlp_toolkits.verbalize.extensions import CustomNormalizer, load_custom

CADT = "បណ្ឌិត្យសភាបច្ចេកវិទ្យាឌីជីថលកម្ពុជា"


def test_dict_entries_win_over_builtin_rules():
    norm = KhmerNormalizer(pause=False, custom={"CADT": CADT, "$5": "ប្រាំដុល្លារគត់"})
    assert norm("និស្សិត CADT 50 នាក់") == f"និស្សិត {CADT} ហាសិប នាក់"
    assert norm("$5") == "ប្រាំដុល្លារគត់"          # beats the MONEY rule
    assert norm("$50") == "ហាសិបដុល្លារ"           # but only the exact entry
    assert norm.rule_names[0] == "custom"
    assert norm.tag("CADT")[0][3] == "CUSTOM"


def test_latin_entries_match_whole_tokens_only():
    norm = KhmerNormalizer(pause=False, custom={"CADT": CADT})
    assert norm("CADTX MyCADT") == "CADTX MyCADT"


def test_khmer_entries_and_longest_match():
    norm = KhmerNormalizer(pause=False, custom={"ក.ម.": "ក ម", "ក.ម.ក.": "កម្មករ"})
    assert norm("ក.ម.ក.ប្រជុំ") == "កម្មករប្រជុំ"


def test_keys_are_cleaned_like_the_input():
    # the cleaner rewrites ឲ្យ -> ឱ្យ before tagging; entries get the same treatment
    norm = KhmerNormalizer(pause=False, custom={"ឲ្យ": "ផ្តល់"})
    assert norm("ឲ្យ") == "ផ្តល់"


def test_add_custom_later_and_from_files(tmp_path):
    tsv = tmp_path / "abbr.tsv"
    tsv.write_text("# comment\n\nDr.\tវេជ្ជបណ្ឌិត\nCOVID-19\tកូវីដដប់ប្រាំបួន\n", encoding="utf-8")
    js = tmp_path / "abbr.json"
    js.write_text(json.dumps({"ស.ភ.ក.": "សហព័ន្ធ"}, ensure_ascii=False), encoding="utf-8")
    csv = tmp_path / "abbr.csv"
    csv.write_text("NGO,អង្គការក្រៅរដ្ឋាភិបាល, មិនរកប្រាក់\n", encoding="utf-8")
    norm = KhmerNormalizer(pause=False)
    norm.add_custom(str(tsv))
    norm.add_custom(js)
    norm.add_custom(csv)
    norm.add_custom("St.", "ផ្លូវ")
    norm.add_custom([("ព.ស.ក.", "ពុទ្ធសាសនា")])
    assert norm("Dr. សុខ COVID-19") == "វេជ្ជបណ្ឌិត សុខ កូវីដដប់ប្រាំបួន"
    assert norm("ស.ភ.ក.") == "សហព័ន្ធ"
    assert norm("NGO") == "អង្គការក្រៅរដ្ឋាភិបាល, មិនរកប្រាក់"
    assert norm("St.") == "ផ្លូវ"
    assert len(norm.custom) == 6
    assert norm.rule_names.count("custom") == 1


def test_case_insensitive_and_instance():
    norm = KhmerNormalizer(pause=False, custom=CustomNormalizer({"cadt": "ស៊ីអេឌីធី"}, case_sensitive=False))
    assert norm("Cadt cadt CADT") == "ស៊ីអេឌីធី ស៊ីអេឌីធី ស៊ីអេឌីធី"
    norm.add_custom(CustomNormalizer({"X1": "អ៊ិច"}))          # replaces the dictionary
    assert norm("X1 cadt") == "អ៊ិច cadt"
    assert CustomNormalizer({"AB": "អេប៊ី"}).normalize("AB AB") == "អេប៊ី អេប៊ី"


def test_empty_and_legacy_categories():
    assert CustomNormalizer().rules() == []
    assert load_custom(None) == {}
    norm = KhmerNormalizer(categories=[], pause=False, custom={"A1": "ok"})
    assert norm("A1") == "ok"


@pytest.mark.parametrize("bad", [[("only-one",)], {"": "x"}, {"a": 5}])
def test_bad_entries_raise(bad):
    with pytest.raises(ValueError):
        load_custom(bad)


def test_bad_files_raise(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_custom(tmp_path / "missing.tsv")
    no_tab = tmp_path / "x.tsv"
    no_tab.write_text("no tab here\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_custom(no_tab)
    not_obj = tmp_path / "x.json"
    not_obj.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(ValueError):
        load_custom(not_obj)


# ------------------------------------------------------------- uniqueness
def test_conflicting_duplicates_raise_with_location(tmp_path):
    tsv = tmp_path / "abbr.tsv"
    tsv.write_text("Dr.\tវេជ្ជបណ្ឌិត\nCADT\tស៊ីអេឌីធី\nDr.\tបណ្ឌិត\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"duplicate abbreviation 'Dr\.'.*line 1.*line 3"):
        load_custom(tsv)
    with pytest.raises(ValueError, match="duplicate abbreviation"):
        load_custom([("A1", "x"), ("A1", "y")])


def test_exact_repeats_are_fine():
    assert load_custom([("A1", "x"), ("A1", "x")]) == {"A1": "x"}
    norm = KhmerNormalizer(pause=False, custom={"A1": "x"})
    norm.add_custom("A1", "x")                      # same meaning again: no error
    assert norm("A1") == "x"


def test_add_custom_conflict_needs_replace():
    norm = KhmerNormalizer(pause=False, custom={"Dr.": "វេជ្ជបណ្ឌិត"})
    with pytest.raises(ValueError, match="replace=True"):
        norm.add_custom("Dr.", "បណ្ឌិត")
    with pytest.raises(ValueError):                 # whole batch rejected, nothing added
        norm.add_custom({"NEW": "ថ្មី", "Dr.": "បណ្ឌិត"})
    assert norm("NEW Dr.") == "NEW វេជ្ជបណ្ឌិត"
    norm.add_custom("Dr.", "បណ្ឌិត", replace=True)
    assert norm("Dr.") == "បណ្ឌិត"


def test_conflict_after_cleaning_or_case_folding():
    # ឲ្យ and ឱ្យ are the same key once cleaned
    with pytest.raises(ValueError, match="duplicate"):
        KhmerNormalizer(custom={"ឲ្យ": "A", "ឱ្យ": "B"})
    with pytest.raises(ValueError, match="duplicate"):
        CustomNormalizer({"cadt": "a", "CADT": "b"}, case_sensitive=False)


# ------------------------------------------------------------- contexts
def test_context_dictionaries():
    norm = KhmerNormalizer(
        pause=False,
        custom={"CADT": CADT},
        custom_contexts={"medical": {"Dr.": "វេជ្ជបណ្ឌិត"}, "academic": {"Dr.": "បណ្ឌិត", "CADT": "ស៊ីអេឌីធី"}},
    )
    text = "Dr. សុខ នៅ CADT"
    assert norm(text) == f"Dr. សុខ នៅ {CADT}"                         # no context: global only
    assert norm(text, context="medical") == f"វេជ្ជបណ្ឌិត សុខ នៅ {CADT}"
    assert norm(text, context="academic") == "បណ្ឌិត សុខ នៅ ស៊ីអេឌីធី"  # context beats global
    assert norm.tag("Dr.", context="medical")[0][3] == "CUSTOM"
    assert norm.verbalize("Dr.", context="academic") == "បណ្ឌិត"
    with pytest.raises(ValueError, match="unknown context 'legal'; available: academic, medical"):
        norm("Dr.", context="legal")


def test_add_context_later():
    norm = KhmerNormalizer(pause=False)
    norm.add_custom({"ក.ក.": "កីឡាករ"}, context="sport")
    norm.add_custom(CustomNormalizer({"ក.ក.": "កងកម្លាំង"}), context="army")
    assert norm("ក.ក.", context="sport") == "កីឡាករ"
    assert norm("ក.ក.", context="army") == "កងកម្លាំង"
    assert norm("ក.ក.") == "ក.ក."
    with pytest.raises(ValueError, match="duplicate"):
        norm.add_custom("ក.ក.", "កីឡាការិនី", context="sport")
