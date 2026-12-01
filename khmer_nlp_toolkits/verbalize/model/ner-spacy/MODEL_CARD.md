# Khmer TN span tagger (spaCy NER)

An optional NER model for `khmer_nlp_toolkits.verbalize`. It finds the spans that need to be read out (numbers, dates, money, phone numbers, ...) and their category; the verbalize rules then produce the spoken form. It is off by default.

```python
from khmer_nlp_toolkits.verbalize import KhmerNormalizer
tn = KhmerNormalizer(tagger="spacy")                             # rules first (default)
tn = KhmerNormalizer(tagger="spacy", tagger_mode="model_first")  # the paper's hybrid
```
It needs spaCy: `pip install "khmer_nlp_toolkits[ner]"` (or `pip install "spacy>=3.8.14,<3.9"`).

## Source
This model was trained by Pichphyrom Rin, Sokkong Lean and Rathana Pin. It is the model described in this paper:

> P. Rin, S. Lean, R. Pin, S. Him and S. Leang, "A Hybrid Tag-and-Verbalize Framework for Khmer Text Normalization in Text-to-Speech," ACET 2026.

Code and data: https://github.com/RomNeedBoba/khmer-text-normalization (commit `20e35bf`). These files are an unchanged copy of `experiments/spacy_run/model/model-best` (the run that uses the spaCy tokenizer).

```bibtex
@misc{rin2026khmertn,
  title  = {A Hybrid Tag-and-Verbalize Framework for Khmer Text Normalization in Text-to-Speech},
  author = {Rin, Pichphyrom and Lean, Sokkong and Pin, Rathana and Him, Soklong and Leang, Sotheara},
  year   = {2026},
  note   = {ACET 2026. https://github.com/RomNeedBoba/khmer-text-normalization}
}
```

## Model
- spaCy `>=3.8.14,<3.9`, language `xx`, pipeline `tok2vec` + `ner`, about 7 MB
- 15 labels: CARDINAL, DATE, DECIMAL, DURATION, EMAIL, FRACTION, ID, MEASURE, MONEY, ORDINAL, PERCENT, RANGE, TELEPHONE, TIME, YEAR
- Training data: the Khmer TN corpus (90,304 sentences) from the same repository, split into 56,661 train / 11,030 validation / 22,613 test sentences
- Validation entity scores reported by spaCy: P 77.0, R 76.8, F 76.9

## How the toolkit uses it
The model only proposes spans. Each span is snapped to a match of a verbalize rule of the same category within 12 characters, and that rule writes the spoken form. A span that no rule confirms is dropped. User dictionaries (`custom`, `custom_contexts`) always win over the model.

- `rules_first` (default): rules tag the text first; the model only adds spans that no rule claimed.
- `model_first`: the model's spans win; the rules fill in the rest.

## Results
On the 22,613-sentence test split, scored with the repository's own `experiments/evaluate.py` (sentence exact match, character error rate, span macro-F1 over 13 classes):

| Setting | Exact match | CER | Macro-F1 | Khmer digits: exact / CER |
|---|---|---|---|---|
| Rules only (`default` preset) | 93.80 | 1.60 | 99.98 | 93.80 / 1.60 |
| `tagger_mode="rules_first"` | 93.80 | 1.60 | 99.98 | 93.80 / 1.60 |
| `tagger_mode="model_first"` | 90.52 | 2.23 | 92.64 | 86.57 / 2.85 |
| Paper's hybrid (reported) | 90.51 | | | |

On this test set the rules alone already cover what the model finds, so `rules_first` gives the same output as the rules alone. The model is included for research and for text that the rules do not cover; use `rules_first` unless you have measured that `model_first` helps on your data.

## License
The training data is CC BY-NC 4.0 (see the source repository's `data/LICENSE.md`). Because this model was trained on that data, use it for non-commercial purposes only unless the data authors agree otherwise. This note covers the files in this folder only; the rest of `khmer_nlp_toolkits` stays under its MIT license.
