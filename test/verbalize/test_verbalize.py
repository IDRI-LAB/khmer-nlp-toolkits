import pytest

from khmer_nlp_toolkits.verbalize import KhmerNormalizer, Cleaner, Segmenter, DEFAULT_CATEGORIES
from khmer_nlp_toolkits.verbalize.categories import (
    PauseNormalizer, TimeNormalizer, DateNormalizer, MoneyNormalizer, RepeatNormalizer,
    FractionNormalizer, RangeNormalizer, EmailNormalizer, DecimalNormalizer, CardinalNormalizer,
)
from khmer_nlp_toolkits.verbalize.utils import (
    to_int, khmer_to_arabic, arabic_to_khmer, read_int, read_cardinal, read_digits, letter_name, spell,
)
from khmer_nlp_toolkits.verbalize.utils.digits import is_digit, is_khmer_digit


@pytest.fixture(name="norm")
def fixture_norm():
    return KhmerNormalizer(pause=PauseNormalizer(mode="preserve"))


# --------------------------------------------------------------------- pipeline (ported from tests/test_pipeline.py)
@pytest.mark.parametrize("text, must, must_not", [
    ("ទូរស័ព្ទ 012 345 678", ["សូន្យ មួយ ពីរ បី បួន ប្រាំ ប្រាំមួយ ប្រាំពីរ ប្រាំបី"], ["012"]),
    ("+855 12 345 678", ["បូក ប្រាំបី ប្រាំ ប្រាំ"], ["855"]),
    # ordinal must not eat the date's day
    ("ថ្ងៃទី 15/07/2026", ["ថ្ងៃទីដប់ប្រាំ", "ខែកក្កដា", "ឆ្នាំពីរពាន់ម្ភៃប្រាំមួយ"], ["/", "15"]),
    ("2026-07-15", ["ថ្ងៃទីដប់ប្រាំ", "ខែកក្កដា"], ["-"]),
    # decimal must not eat money's amount
    ("$25.50", ["ម្ភៃប្រាំដុល្លារ", "ហាសិបសេន"], ["$", "ក្បៀស"]),
    ("5000៛", ["ប្រាំពាន់រៀល"], ["៛"]),
    ("ម៉ោង 9:30", ["ម៉ោងប្រាំបួន", "សាមសិបនាទី"], [":"]),
    ("50% បាន", ["ហាសិបភាគរយ"], ["%"]),
    ("10km", ["ដប់គីឡូម៉ែត្រ"], ["km"]),
    ("ពី 2020-2026", ["ពីរពាន់ម្ភៃដល់ពីរពាន់ម្ភៃប្រាំមួយ"], ["-"]),
    ("ចំនួន ១២៣ នាក់", ["មួយរយម្ភៃបី"], ["១២៣"]),
    ("មុខវិជ្ជាទី3", ["ទីបី"], ["3"]),
    ("3/4 នៃចំណែក", ["បីភាគបួន"], ["/"]),
    ("support@example.com", ["អាត់", "ចុច"], ["@"]),
    ("14/02/2025", ["ថ្ងៃទីដប់បួន", "ខែកុម្ភៈ"], ["ភាគ"]),
])
def test_span_cases(norm, text, must, must_not):
    out = norm.normalize(text)
    for piece in must:
        assert piece in out
    for piece in must_not:
        assert piece not in out


@pytest.mark.parametrize("text, expected", [
    ("5 mins", "ប្រាំនាទី"),
    ("20°C", "ម្ភៃអង្សាសេ"),
    ("1,234.5km", "មួយពាន់ពីររយសាមសិបបួនក្បៀសប្រាំគីឡូម៉ែត្រ"),
    ("3 1/2", "បី មួយភាគពីរ"),
    ("ព.ស. 2569", "ពុទ្ធសករាជ ពីរពាន់ប្រាំរយហុកសិបប្រាំបួន"),
    ("AB12", "អេ ប៊ី មួយ ពីរ"),
    ("USD 8,593.07", "ប្រាំបីពាន់ប្រាំរយកៅសិបបីដុល្លារប្រាំពីរសេន"),
    ("100 riels", "មួយរយរៀល"),
    ("0.50$", "ហាសិបសេន"),
    ("ខែ 7", "ខែកក្កដា"),
    ("2.5‰", "ពីរក្បៀសប្រាំភាគពាន់"),
    ("1,234,567", "មួយលានពីរសែនបីម៉ឺនបួនពាន់ប្រាំរយហុកសិបប្រាំពីរ"),
    ("3.14", "បីក្បៀសមួយបួន"),
])
def test_exact_outputs(norm, text, expected):
    assert norm(text) == expected


def test_tag_returns_resolved_spans(norm):
    spans = norm.tag("$25.50 ថ្ងៃទី 15/07/2026")
    assert [s[3] for s in spans] == ["MONEY", "DATE"]
    assert spans[0][:2] == (0, 6)


def test_default_pipeline_emits_ssml():
    out = KhmerNormalizer().normalize("តម្លៃ $25.50។ សូមទូរស័ព្ទ 012 345 678!")
    assert '<break time="500ms"/>' in out


def test_official_decimal_convention():
    out = KhmerNormalizer(pause=PauseNormalizer(mode="preserve"), decimal_convention="official")("តម្លៃ 2,5 គិតជាភាគរយ")
    assert "ពីរក្បៀសប្រាំ" in out


def test_pipeline_with_segmenter_and_stages_disabled():
    seg = KhmerNormalizer(segmenter=Segmenter(backend="regex"))
    assert "ដប់" in seg("10 នាក់")
    bare = KhmerNormalizer(cleaner=False, pause=False, repeat=False)
    assert bare("​5") == "​ប្រាំ"


def test_custom_categories_only():
    only_cardinal = KhmerNormalizer(categories=[CardinalNormalizer()], pause=False)
    assert only_cardinal("50%") == "ហាសិប%"
    assert len(DEFAULT_CATEGORIES) == 15


def test_crashing_rule_declines(norm):
    class Boom(CardinalNormalizer):
        def expand(self, match):
            raise RuntimeError

    assert KhmerNormalizer(categories=[Boom()], pause=False)("5") == "5"
    assert Boom().normalize("5") == "5"
    assert norm("xyz") == "xyz"


# --------------------------------------------------------------------- stages
def test_cleaner():
    cleaner = Cleaner()
    assert cleaner("​ក​ខ  គ !!??") == "កខ គ !?"
    assert cleaner("កាាាត់") == "កាត់"
    assert cleaner("ឲ្យ") == "ឱ្យ"
    assert Cleaner(remove_zero_width=False, collapse_repeats=False, replacements={})("ក​!!") == "ក​!!"
    assert Cleaner(use_khnormal=True)("ក") == "ក"
    assert cleaner("ក­‎ខ") == "កខ"  # toolkit INVISIBLE_CHARS (soft hyphen, LRM)


def test_segmenter():
    seg = Segmenter(backend="regex")
    tagged = 'ម្ភៃប្រាំដុល្លារ <break time="500ms"/> hello'
    assert seg(tagged) == tagged
    assert seg("abc123ក,") == "abc 123 ក ,"
    assert Segmenter(backend="none")("a  b") == "a  b"
    assert Segmenter().backend == "com"


def test_segmenter_uses_toolkit_word_segment():
    tagged = 'ម្ភៃប្រាំដុល្លារ <break time="500ms"/> hello'
    assert Segmenter()(tagged) == 'ម្ភៃ ប្រាំ ដុល្លារ <break time="500ms"/> hello'
    assert Segmenter(backend="mor")("ដុល្លារ").replace(" ", "") == "ដុល្លារ"
    with pytest.raises(ValueError):
        Segmenter(backend="khmercut")


@pytest.mark.parametrize("mode, text, expected", [
    ("symbolic", "ក។ ខ៖ គ,", "ក ||| ខ || គ |"),
    ("strip", "ក។ខ", "ក ខ"),
    ("preserve", "ក។", "ក។"),
    ("ssml", "ក៖", 'ក <break time="300ms"/>'),
])
def test_pause_modes(mode, text, expected):
    assert PauseNormalizer(mode=mode).normalize(text) == expected


def test_pause_bad_mode():
    with pytest.raises(ValueError):
        PauseNormalizer(mode="loud")


def test_repeat():
    assert RepeatNormalizer().normalize("ផ្សេងៗ") == "ផ្សេង ផ្សេង"
    assert RepeatNormalizer().normalize("ចម្រុះៗៗ") == "ចម្រុះ ចម្រុះ ចម្រុះ"


@pytest.mark.parametrize("text, expected", [
    # only the last word before ៗ is repeated (toolkit word_segment)
    ("ផ្ទះធំៗ", "ផ្ទះធំ ធំ"),
    ("សប្បាយៗ", "សប្បាយ សប្បាយ"),
    ("ញឹកញាប់ៗ", "ញឹកញាប់ ញឹកញាប់"),
    ("គ្រាន់តែបន្តិចៗ", "គ្រាន់តែបន្តិច បន្តិច"),
    ("ដដែលៗ", "ដដែល ដដែល"),
])
def test_repeat_last_word(text, expected):
    assert RepeatNormalizer().normalize(text) == expected


# --------------------------------------------------------------------- categories standalone
@pytest.mark.parametrize("text, expected", [
    ("15:30", "ម៉ោងបី សាមសិបនាទីរសៀល"),
    ("9:00", "ម៉ោងប្រាំបួនព្រឹក"),
    ("20:15", "ម៉ោងប្រាំបី ដប់ប្រាំនាទីយប់"),
    ("12:00", "ម៉ោងដប់ពីរថ្ងៃត្រង់"),
    ("17:00", "ម៉ោងប្រាំល្ងាច"),
    ("0:00:05", "ម៉ោងដប់ពីរ ប្រាំវិនាទីយប់"),
])
def test_time_periods(text, expected):
    assert TimeNormalizer(period=True).normalize(text) == expected


def test_time_invalid_left_alone():
    assert TimeNormalizer().normalize("25:99") == "25:99"


def test_date_variants():
    assert DateNormalizer(month_as_name=False).normalize("15/07/2026") == "ថ្ងៃទីដប់ប្រាំ ខែប្រាំពីរ ឆ្នាំពីរពាន់ម្ភៃប្រាំមួយ"
    date = DateNormalizer()
    assert date.normalize("2026-13-40") == "2026-13-40"
    assert date.normalize("32/01/2026") == "32/01/2026"
    assert date.normalize("ខែ 13") == "ខែ 13"
    assert "ខែកក្កដា" in date.normalize("2026-07-15")


def test_money_standalone():
    money = MoneyNormalizer()
    assert money.normalize("$25.50 and 5000៛") == "ម្ភៃប្រាំដុល្លារហាសិបសេន and ប្រាំពាន់រៀល"
    assert money.normalize("$5") == "ប្រាំដុល្លារ"
    assert money.normalize("1.5៛") == "មួយរៀលក្បៀសប្រាំ"


def test_other_categories_options():
    assert FractionNormalizer(mixed_connector=" និង").normalize("2 3/4") == "ពីរ និងបីភាគបួន"
    assert RangeNormalizer(connector="ទៅ").normalize("1-5") == "មួយទៅប្រាំ"
    assert EmailNormalizer(spell_local=False, spell_domain=False).normalize("ab@cd.com") == "ab អាត់ cd ចុច com"
    assert DecimalNormalizer(thousands_sep="").normalize("1234.5") == "មួយពាន់ពីររយសាមសិបបួនក្បៀសប្រាំ"


# --------------------------------------------------------------------- utils
def test_utils():
    assert to_int("១២៣") == 123
    assert to_int("1,234") == 1234
    assert to_int(42) == 42
    assert khmer_to_arabic("១២a") == "12a"
    assert arabic_to_khmer("12a") == "១២a"
    assert is_digit("៥") and is_digit("5") and not is_digit("a")
    assert is_khmer_digit("៥") and not is_khmer_digit("5")
    assert read_int(-5) == "ដកប្រាំ"
    assert read_int(10) == "ដប់"
    assert read_int(11) == "ដប់មួយ"
    assert read_int(1_000_000_000) == "មួយប៊ីលាន"  # same engine as number.num2text
    assert read_cardinal("២០") == "ម្ភៃ"
    assert read_digits("05") == "សូន្យប្រាំ"
    assert letter_name("b") == "ប៊ី"
    assert letter_name("1") == "1"
    assert spell("ab1") == "អេ ប៊ី 1"
