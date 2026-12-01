# khmer_nlp_toolkits

Khmer NLP Toolkits is an open-source Python library that provides practical utilities, text processing functions, and NLP components for the Khmer language.

The project is designed to make Khmer NLP easier for:
- Researchers
- Students
- Developers
- Production systems
- AI applications

It aims to provide a unified, lightweight, and extensible toolkit for common Khmer language processing tasks.

📖 [Documentation](https://IDRI-LAB.github.io/khmer-nlp-toolkits/) |
💻 [GitHub](https://github.com/IDRI-LAB/khmer-nlp-toolkits) |
📦 [PyPI](https://pypi.org/project/khmer-nlp-toolkits/) 

<br>

# Installation
### Requirements
- Python 3.10+

### Install from PyPI
```bash
pip install khmer_nlp_toolkits
```

<br>

# Quick Start
```python
from khmer_nlp_toolkits.text import *
from khmer_nlp_toolkits.number import num2text
from khmer_nlp_toolkits.verbalize import KhmerNormalizer

print(num2text(2026))
# ពីរពាន់ម្ភៃប្រាំមួយ

print(KhmerNormalizer()("តម្លៃ $25.50 ថ្ងៃទី 15/07/2026។"))
# តម្លៃ ម្ភៃប្រាំដុល្លារហាសិបសេន ថ្ងៃទីដប់ប្រាំ ខែកក្កដា ឆ្នាំពីរពាន់ម្ភៃប្រាំមួយ <break time="500ms"/>

print(anonymizer(("You can contact us by phone at +855 12 345 678, email us at support@example.com, "
"or visit our website at https://www.example.com anytime.")))
# You can contact us by phone at [TEL], email us at [EML], or visit our website at [URL] anytime.

print(text_cleaner(
    "\u200b&nbsp;Hello\u2014\u2014World!!!??      ខ្មែរ   123\u200b&nbsp;"
))
# "Hello - World !? ខ្មែរ 123"
```

<br>

# Features

Khmer NLP Toolkits provides modular utilities and NLP components for Khmer language processing.

### Commoncrawl [🔗](https://github.com/IDRI-LAB/khmer-nlp-toolkits/blob/dev/docs/usage.md)

- Content Quality Warning
- Document Quality Filtering
- Adult Content Filtering

### Text Processing [🔗](https://github.com/IDRI-LAB/khmer-nlp-toolkits/blob/dev/docs/usage.md)

- Text Anonymization
- Text Normalization
- Text Cleaning
- Segmentation

### Number Processing [🔗](https://github.com/IDRI-LAB/khmer-nlp-toolkits/blob/dev/docs/usage.md)

- number conversion to text

### Grapheme-to-Phoneme (G2P) [🔗](https://github.com/IDRI-LAB/khmer-nlp-toolkits/blob/dev/docs/usage.md)

- Khmer text / word to phonemes (IPA, Latin, and a TTS front-end label set)

### Verbalization (TTS Text Normalization) [🔗](https://github.com/IDRI-LAB/khmer-nlp-toolkits/blob/dev/docs/usage.md)

- Span-based verbalizer: 15 core semiotic classes (date, time, money, measure, phone, e-mail, ...) plus 21 rules ported from Google's Khmer FST grammars [[6]](#ref-6) (ranges with units, 18 currencies, SI units, month names, URLs, ...)
- Choose rules with presets (`core` / `default` / `google` / `all`), `enable` / `disable`, per-rule `options`, or `style="google"`
- Your own abbreviations and special cases with a user dictionary (`custom=` dict or .tsv/.csv/.json file, `add_custom()`), plus per-document context dictionaries (`custom_contexts=`, `tn(text, context="medical")`)
- Optional NER tagger: the spaCy model from Rin et al. (ACET 2026) [[5]](#ref-5), off by default (`tagger="spacy"`, needs `pip install khmer_nlp_toolkits[ner]`)
- Khmer repetition sign (ៗ) expansion
- Punctuation to SSML / symbolic pauses

### Deduplication [🔗](https://github.com/IDRI-LAB/khmer-nlp-toolkits/blob/dev/docs/usage.md)

- URL deduplication
- Content Deduplication

### Utilities [🔗](https://github.com/IDRI-LAB/khmer-nlp-toolkits/blob/dev/docs/usage.md)

- End2End Pipeline
- File Utilities Features

<br>

# Vision

The long-term goal of Khmer NLP Toolkits is to help build a comprehensive open-source ecosystem for Khmer Natural Language Processing and accelerate Khmer AI/NLP research and development.

We hope this project can contribute to:
- Better Khmer language tooling
- Educational resources
- NLP research accessibility
- Open-source AI infrastructure for Khmer

<br>


# Contributing

Contributions, issues, and feature requests are welcome. Feel free to open an issue, discussion, or pull request.

## Contributing Workflow

1. Fork the repository.

2. Create a new branch for your feature or bug fix.

   ```bash
   git checkout -b feature/your-feature-name
   ```

3. Make your changes and add tests if applicable.

4. Ensure code style and documentation are updated.

5. Commit your changes with a clear commit message.

   ```bash
   git commit -m "feat: add Khmer sentence tokenizer"
   ```

6. Push your branch to your fork.

   ```bash
   git push origin feature/your-feature-name
   ```

7. Open a Pull Request and provide:

   * A clear description of the changes.
   * The motivation for the contribution.
   * Examples or benchmarks (if applicable).

## Contribution Guidelines

* Follow the existing project structure and coding style.
* Write clear and descriptive commit messages.
* Update documentation when adding or modifying features.
* Discuss large changes in an issue before implementation.

## Planned Features

* [ ] Khmerize
* [ ] NER
* [ ] Semantic Similarity
* [ ] Text2Num
* [ ] etc.

<br>


# Contributors

- [Sopagna HEANG](https://github.com/pagna-kun)
- [Natt KORAT](https://nattkorat.github.io/)
- [Chily RAN](https://github.com/ChilyRan)

<br>

# License

This project is licensed under the MIT License.

<br>

# References
<a id="ref-1"></a>
[[1]](https://aclanthology.org/2025.coling-main.87/) Hour Kaing, Raj Dabre, Haiyue Song, Van-Hien Tran, Hideki Tanaka, and Masao Utiyama. 2025. PrahokBART: A Pre-trained Sequence-to-Sequence Model for Khmer Natural Language Generation. In Proceedings of the 31st International Conference on Computational Linguistics, pages 1309–1322, Abu Dhabi, UAE. Association for Computational Linguistics.

<a id="ref-2"></a>
[[2]](https://www.unicode.org/L2/L2022/22290-khmer-encoding.pdf) Martin Hosken, Norbert Lindenberg, and Makara Sok. 2022. Khmer encoding structure. Technical report, The Unicode Technical Committee.

<a id="ref-3"></a>
[3] Hoang, P. V. (2020). Khmer Natural Language Processing Toolkit. GitHub repository. https://github.com/VietHoang1512/khmer-nltk

<a id="ref-4"></a>
[4] Vichet Chea, Ye Kyaw Thu, Chenchen Ding, Masao Utiyama, Andrew Finch, and Eiichiro Sumita. Khmer word segmentation using conditional random fields. Khmer Natural Language Processing, 2015

<a id="ref-5"></a>
[[5]](https://github.com/RomNeedBoba/khmer-text-normalization) Pichphyrom Rin, Sokkong Lean, Rathana Pin, Soklong Him, and Sotheara Leang. 2026. A Hybrid Tag-and-Verbalize Framework for Khmer Text Normalization in Text-to-Speech. In Proceedings of ACET 2026. Code, data and model: https://github.com/RomNeedBoba/khmer-text-normalization

<a id="ref-6"></a>
[[6]](https://doi.org/10.21437/SLTU.2018-31) Keshan Sodimana, Pasindu De Silva, Richard Sproat, Theeraphol Wattanavekin, Alexander Gutkin, and Knot Pipatsrisawat. 2018. Text Normalization for Bangla, Khmer, Nepali, Javanese, Sinhala and Sundanese Text-to-Speech Systems. In Proc. 6th Workshop on Spoken Language Technologies for Under-Resourced Languages (SLTU 2018), pages 147–151. doi:10.21437/SLTU.2018-31. Grammars: https://github.com/google/language-resources (km/textnorm, Apache-2.0)
