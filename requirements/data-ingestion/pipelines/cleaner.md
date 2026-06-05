# Cleaner stage requirement — superseded

The combined `cleaner` stage replan is superseded.

Accepted final direction: keep `validator` and `normalizer` as separate runtime stages:

```text
loader -> validator -> normalizer -> feature_builder -> writer
```

Reason: validator must inspect raw values and produce correction mappings such as
`{wrong_word: correct_word}`. Normalizer must run later and apply those corrections.
Validator is non-destructive and must not reject/drop rows.
