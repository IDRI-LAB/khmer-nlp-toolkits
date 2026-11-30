"""Tests for the extended verbalize rules (ported from Google's Khmer TN grammars)
and the rule-selection API (presets, enable/disable, options, style)."""
import pytest

from khmer_nlp_toolkits.verbalize import KhmerNormalizer, rules_table, PRESETS, REGISTRY
from khmer_nlp_toolkits.verbalize.extensions import (
    MeasureExtNormalizer, MoneyExtNormalizer, AcronymNormalizer, EmoticonNormalizer, HashtagNormalizer,
)
from khmer_nlp_toolkits.verbalize.extensions.numbers_ext import roman_to_int
from khmer_nlp_toolkits.verbalize.utils.amount import read_fraction, read_amount, space_digits

DEFAULT = KhmerNormalizer(pause=False)
ALL = KhmerNormalizer(pause=False, rules="all")
CORE = KhmerNormalizer(pause=False, rules="core")
GOOGLE = KhmerNormalizer(pause=False, style="google")

DEFAULT_CASES = [
    # range_unit: the 1,730-sentence corpus fix
    ("តម្លៃ 199-483 ដុល្លារ", "តម្លៃ មួយរយកៅសិបប្រាំបួនដល់បួនរយប៉ែតសិបបី ដុល្លារ"),
    ("$10-$20", "ដប់ដល់ម្ភៃដុល្លារ"),
    ("10-20$", "ដប់ដល់ម្ភៃដុល្លារ"),
    ("5,000-10,000៛", "ប្រាំពាន់ដល់មួយម៉ឺនរៀល"),
    ("10-20 km", "ដប់ដល់ម្ភៃគីឡូម៉ែត្រ"),
    ("5-7 គ.ម.", "ប្រាំដល់ប្រាំពីរគីឡូម៉ែត្រ"),
    ("10-20%", "ដប់ដល់ម្ភៃភាគរយ"),
    ("8:00-10:00", "ម៉ោងប្រាំបីដល់ម៉ោងដប់"),
    ("ម៉ោង 8-10:30", "ម៉ោងប្រាំបីដល់ម៉ោងដប់ សាមសិបនាទី"),
    ("1.5-2.5", "មួយក្បៀសប្រាំដល់ពីរក្បៀសប្រាំ"),
    # ratio / dimension
    ("ពិន្ទុ 3:1:2", "ពិន្ទុ បីទល់មួយទល់ពីរ"),
    ("សមាមាត្រ 1:2", "សមាមាត្រ មួយទល់ពីរ"),
    ("3 x 4 m", "បីគុណនឹងបួនម៉ែត្រ"),
    ("1920×1080", "មួយពាន់ប្រាំបួនរយម្ភៃគុណនឹងមួយពាន់ប៉ែតសិប"),
    # measure_ext
    ("17 គ.ម./ម៉.", "ដប់ប្រាំពីរគីឡូម៉ែត្រក្នុងមួយម៉ោង"),
    ("1000 ម.ម.", "មួយពាន់មិល្លីម៉ែត្រ"),
    ("0.9 គ.ក្រ.", "សូន្យក្បៀសប្រាំបួនគីឡូក្រាម"),
    ("48 kHz", "សែសិបប្រាំបីគីឡូអ៊ែក្ស"),
    ("5 GB", "ប្រាំជីហ្គាបៃ"),
    ("220 V", "ពីររយម្ភៃវ៉ុល"),
    ("9 m^2", "ប្រាំបួនម៉ែត្រការ៉េ"),
    ("12 km³", "ដប់ពីរគីឡូម៉ែត្រគូប"),
    ("5 kg/m2", "ប្រាំគីឡូក្រាមក្នុងមួយម៉ែត្រការ៉េ"),
    ("1/2 km", "មួយភាគពីរគីឡូម៉ែត្រ"),
    ("6 ft", "ប្រាំមួយហ្វ៊ូត"),
    ("5'10\"", "ប្រាំហ្វ៊ូត ដប់អ៊ីញ"),
    ("11°33'N", "ដប់មួយដឺក្រេ សាមសិបបីនាទី ខាងជើង"),
    ("10km", "ដប់គីឡូម៉ែត្រ"),                      # core unit, unchanged
    # money_ext
    ("€50", "ហាសិបអឺរ៉ូ"),
    ("100 THB", "មួយរយបាត"),
    ("$5 លាន", "ប្រាំលានដុល្លារ"),
    ("$3.5 លាន", "បីក្បៀសប្រាំលានដុល្លារ"),
    ("$10/នាក់", "ដប់ដុល្លារក្នុងមួយនាក់"),
    ("$25.50", "ម្ភៃប្រាំដុល្លារហាសិបសេន"),             # core reading kept
    ("ប្រាក់ខែ 4,470 riel", "ប្រាក់ខែ បួនពាន់បួនរយចិតសិបរៀល"),  # core read ខែ 4 as April
    # date_text
    ("15 មករា 2026", "ថ្ងៃទីដប់ប្រាំ ខែមករា ឆ្នាំពីរពាន់ម្ភៃប្រាំមួយ"),
    ("ខែមីនា 2020", "ខែមីនា ឆ្នាំពីរពាន់ម្ភៃ"),
    ("15.07.2026", "ថ្ងៃទីដប់ប្រាំ ខែកក្កដា ឆ្នាំពីរពាន់ម្ភៃប្រាំមួយ"),
    ("ថ្ងៃចន្ទ ទី 15 ខែ មករា", "ថ្ងៃចន្ទ ទីដប់ប្រាំ ខែមករា"),
    ("ថ្ងៃ ច. ទី 5 ខែ 7", "ថ្ងៃចន្ទ ទីប្រាំ ខែកក្កដា"),
    ("Jan 15, 2026", "ថ្ងៃទីដប់ប្រាំ ខែមករា ឆ្នាំពីរពាន់ម្ភៃប្រាំមួយ"),
    # time_ext / duration_ext
    ("24:00", "ម៉ោងម្ភៃបួន"),
    ("8h30", "ម៉ោងប្រាំបី សាមសិបនាទី"),
    ("8:30 PM", "ម៉ោងប្រាំបី សាមសិបនាទីយប់"),
    ("1h30m", "មួយម៉ោង សាមសិបនាទី"),
    ("2h 15m 10s", "ពីរម៉ោង ដប់ប្រាំនាទី ដប់វិនាទី"),
    # numbers
    ("-4.5", "ដកបួនក្បៀសប្រាំ"),
    ("សីតុណ្ហភាព -2", "សីតុណ្ហភាព ដកពីរ"),
    ("1.001.001", "មួយលានមួយពាន់មួយ"),
    ("1.234,5", "មួយពាន់ពីររយសាមសិបបួនក្បៀសប្រាំ"),
    ("លេខ 007", "លេខ សូន្យ សូន្យ ប្រាំពីរ"),
    ("ជំពូក IV. មាតិកា", "ជំពូកទីបួន មាតិកា"),
    ("សតវត្សរ៍ XXI", "សតវត្សរ៍ទីម្ភៃមួយ"),
    ("ព.ស. 2569", "ពុទ្ធសករាជ ពីរពាន់ប្រាំរយហុកសិបប្រាំបួន"),
    # text
    ("www.google.com", "ដាប់ប៊ែលយូ ដាប់ប៊ែលយូ ដាប់ប៊ែលយូ ចុច ហ្គូហ្គល ចុច ខម"),
    ("IP 192.168.1.1", "IP មួយរយកៅសិបពីរ ចុច មួយរយហុកសិបប្រាំបី ចុច មួយ ចុច មួយ"),
    ("$1.5M", "មួយក្បៀសប្រាំលានដុល្លារ"),
    ("St. 271", "ផ្លូវលេខពីររយចិតសិបមួយ"),
    ("2 + 2 = 4", "ពីរ បូក ពីរ ស្មើ បួន"),
    ("~10", "ប្រហែលដប់"),
    # corpus regression guards: codes must stay codes
    ("លេខ 57V", "លេខ ប្រាំ ប្រាំពីរ វី"),
    ("លេខសម្គាល់ 566772KB", "លេខសម្គាល់ ប្រាំ ប្រាំមួយ ប្រាំមួយ ប្រាំពីរ ប្រាំពីរ ពីរ ខេ ប៊ី"),
    ("លេខវិក្កយបត្រ RM373277", "លេខវិក្កយបត្រ អា អឹម បី ប្រាំពីរ បី ពីរ ប្រាំពីរ ប្រាំពីរ"),
    ("យោង 8864-KVUT", "យោង ប្រាំបី ប្រាំបី ប្រាំមួយ បួន ខេ វី យូ ធី"),
    ("ពី 2020-2026", "ពី ពីរពាន់ម្ភៃដល់ពីរពាន់ម្ភៃប្រាំមួយ"),
    ("2026-07-15", "ថ្ងៃទីដប់ប្រាំ ខែកក្កដា ឆ្នាំពីរពាន់ម្ភៃប្រាំមួយ"),
    ("ម៉ោង 10:30:15", "ម៉ោងដប់ សាមសិបនាទី ដប់ប្រាំវិនាទី"),
    ("9 ក", "ប្រាំបួន ក"),                          # undotted 1-letter abbreviation: not read
]

# opt-in rules (only with rules="all" / enable=[...])
ALL_CASES = [
    ("គ.ជ.ប.ប្រកាស", "គ ជ ប ប្រកាស"),
    ("CADT", "ស៊ី អេ ឌី ធី"),
    ("ASEAN", "អាស៊ាន"),
    ("ល្អណាស់ :) ណាស់", "ល្អណាស់ ណាស់"),
    ("សួស្តី 😀 បង", "សួស្តី បង"),
    ("A & B", "A និង B"),
    ("α β", "អាល់ហ្វា បេតា"),
    ("v1.2.3", "វី មួយ ចុច ពីរ ចុច បី"),
    ("#Cambodia2026", "Cambodia ពីរពាន់ម្ភៃប្រាំមួយ"),
]

GOOGLE_CASES = [
    ("13:16", "ម៉ោងមួយ ដប់ប្រាំមួយនាទីរសៀល"),
    ("4:19", "ម៉ោងបួន ដប់ប្រាំបួននាទី"),
    ("0:30", "ម៉ោងដប់ពីរ សាមសិបនាទីអធ្រាត្រ"),
    ("3/4", "បីលើបួន"),
    ("10-20", "ដប់ទៅម្ភៃ"),
    ("012 345 678", "សូន្យ ដប់ពីរ បីរយសែសិបប្រាំ ប្រាំមួយរយចិតសិបប្រាំបី"),
    ("3.25", "បីក្បៀសម្ភៃប្រាំ"),
    ("$5", "ប្រាំដុល្លារអាមេរិក"),
]

# the core preset keeps the original 15-rule behaviour
CORE_CASES = [
    ("តម្លៃ 199-483 ដុល្លារ", "តម្លៃ មួយរយកៅសិបប្រាំបួន-បួនរយប៉ែតសិបបីដុល្លារ"),
    ("€50", "€ហាសិប"),
    ("-5", "-ប្រាំ"),
]



@pytest.mark.parametrize("text, want", DEFAULT_CASES)
def test_default_preset(text, want):
    assert DEFAULT(text) == want


@pytest.mark.parametrize("text, want", ALL_CASES)
def test_all_preset(text, want):
    assert ALL(text) == want


@pytest.mark.parametrize("text, want", GOOGLE_CASES)
def test_google_style(text, want):
    assert GOOGLE(text) == want


@pytest.mark.parametrize("text, want", CORE_CASES)
def test_core_preset(text, want):
    assert CORE(text) == want


def test_presets_nest():
    assert set(PRESETS["core"]) < set(PRESETS["default"]) < set(PRESETS["all"])
    assert len(REGISTRY) == len(PRESETS["all"]) == 36
    assert "range_unit" in rules_table()


def test_select_rules():
    norm = KhmerNormalizer(rules="core", enable=["range_unit"])
    assert norm.rule_names.count("range_unit") == 1 and len(norm.rule_names) == 16
    assert "url" not in KhmerNormalizer(disable=["url"]).rule_names
    # priority order is kept whatever order the list is in
    assert KhmerNormalizer(rules=["cardinal", "date", "date_text"]).rule_names == ["date_text", "date", "cardinal"]
    norm = KhmerNormalizer(enable=["emoticon"], options={"emoticon": {"mode": "read"}}, pause=False)
    assert norm("ល្អ :)") == "ល្អ មុខញញឹម"


@pytest.mark.parametrize("kwargs", [
    {"rules": "nope"}, {"rules": ["nope"]}, {"enable": ["nope"]}, {"style": "nope"}, {"options": {"nope": {}}},
])
def test_bad_selection_raises(kwargs):
    with pytest.raises(ValueError):
        KhmerNormalizer(**kwargs)


def test_rule_options():
    assert MeasureExtNormalizer(attached_units=True).normalize("220V") == "ពីររយម្ភៃវ៉ុល"
    assert MeasureExtNormalizer().normalize("220V") == "220V"
    assert MoneyExtNormalizer().normalize("RM 50") == "ហាសិបរីងហ្គីតម៉ាឡេស៊ី"
    assert MoneyExtNormalizer().normalize("RM50") == "RM50"
    assert HashtagNormalizer(mode="read").normalize("#Cambodia") == "ទ្រុងជ្រូក Cambodia"
    assert AcronymNormalizer(latin=False).normalize("CADT") == "CADT"
    for cls in (HashtagNormalizer, EmoticonNormalizer):
        with pytest.raises(ValueError):
            cls(mode="nope")
    assert KhmerNormalizer(pause=False, options={"roman": {"add_ti": False}})("ជំពូក IV") == "ជំពូកបួន"
    assert KhmerNormalizer(pause=False, options={"url": {"read_protocol": True}})("https://cadt.edu.kh").startswith("អេច ធី ធី ភី")
    assert KhmerNormalizer(pause=False, decimal_convention="official")("តម្លៃ 2,5") == "តម្លៃ ពីរក្បៀសប្រាំ"


def test_spacing_and_emoticons():
    assert ALL("គ.ជ.ប. :) CADT") == "គ ជ ប ស៊ី អេ ឌី ធី"
    assert ALL("លោក គ.ជ.ប. បាន") == "លោក គ ជ ប បាន"
    assert KhmerNormalizer(rules="all", pause=False, options={"emoticon": {"mode": "read"}})("ល្អ :) ណាស់") == "ល្អ មុខញញឹម ណាស់"


def test_helpers():
    assert read_fraction("05", "number") == "សូន្យប្រាំ"
    assert read_fraction("25", "number") == "ម្ភៃប្រាំ"
    assert read_fraction("25") == "ពីរប្រាំ"
    assert read_amount("1,250.5") == "មួយពាន់ពីររយហាសិបក្បៀសប្រាំ"
    assert space_digits("០០៧") == "សូន្យ សូន្យ ប្រាំពីរ"
    assert roman_to_int("XXI") == 21 and roman_to_int("MCMXC") == 1990


def test_extension_standalone_and_safe():
    rule = MoneyExtNormalizer()
    assert rule.normalize("€50 និង £20") == "ហាសិបអឺរ៉ូ និង ម្ភៃផោន"
    assert rule.rules()
    # an expand that fails leaves the text unchanged instead of raising
    assert KhmerNormalizer(rules=["time_ext"], pause=False)("25h70") == "25h70"
