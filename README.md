# ChemTerm Assistant

Term suggestions and pre-translation for chemical-plant documents, **English → Russian and English → Uzbek**.

Paste an English procedure or datasheet: the app finds every chemical substance (by name, synonym, abbreviation, formula or CAS number, and flags likely misspellings), shows the approved Russian or Uzbek term from the glossary, and produces a pre-translation where the terminology is already fixed. With an OpenAI API key it drafts the full translation with the glossary as hard rules, then checks that every approved term really appears in the draft.

![screenshot](docs/screenshot.png)

> **About this repository.** At MAXAM-CHIRCHIQ (2025.09-2026.05) I built a glossary-based terminology tool for the translation team, with OpenAI-powered pre-translation; it made the team's work about 30% faster. The original code and the company glossary stayed with the employer. This is a from-scratch re-implementation of the same idea, with a small **public sample glossary** of common industrial chemicals, so the approach can be shown and discussed.

## Why

In technical translation the costly errors are not grammar, they are terms: the same substance translated three different ways across one document, or a formula changed by accident. Translators also lose time looking up the same names again and again. The tool moves that lookup and the consistency check to software, so people spend their time on the sentences.

## What it does

| Step | How |
|---|---|
| Find substances | Regex surface forms built from the glossary: names with plural and hyphen variants, synonyms (abbreviations such as `AN` are case-sensitive), formulas (`NH4NO3`, `CO(NH2)2`), CAS numbers. Overlaps resolve to the longest match. |
| Catch typos | 1-3 word windows not matched exactly are compared with names and synonyms (`difflib`, ratio ≥ 0.86): `amonium nitrate` → *ammonium nitrate* (97%). |
| Pre-translate offline | Each recognised substance is replaced by its approved target term in `[brackets]`; formulas and CAS numbers stay as written. No key needed. |
| Pre-translate with OpenAI | Chat Completions call with the glossary entries for this text as rules ("use these terms, keep formulas and numbers, Latin script for Uzbek"), temperature 0.1. |
| Check the result | Russian and Uzbek inflect nouns (`аммиачная селитра` → `аммиачной селитры`, `ammiak` → `ammiakni`), so each word of the expected term is reduced to a stem prefix and searched in order. Missing terms are listed for the translator. |
| Export | Suggestions as CSV (UTF-8 with BOM, opens in Excel). |

## Run

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
streamlit run app.py
```

OpenAI mode: paste a key in the sidebar (kept only for the session) or set `OPENAI_API_KEY`. The model defaults to `gpt-4o-mini`; change it in the sidebar or with `OPENAI_MODEL`.

Command line:

```bash
python -m termassist --lang uz "Caustic soda (NaOH) and amonium nitrate are stored near the urea warehouse."
```

Tests (no network, the OpenAI client is injected):

```bash
pip install -r requirements-dev.txt
pytest -q
```

## Your own glossary

CSV with the columns `id, en, synonyms, formula, cas, ru, uz, category`; separate synonyms with `|`. Upload it in the sidebar. Rows without both `ru` and `uz` are rejected with the line number.

Only list true synonyms. A qualified name ("weak nitric acid") should not be a synonym of the base term, otherwise the qualifier would be dropped from the draft.

## Structure

```
termassist/glossary.py      load and validate the CSV glossary
termassist/matcher.py       exact, synonym, formula, CAS and fuzzy matching
termassist/pretranslate.py  term-locked draft and the OpenAI call
termassist/qa.py            inflection-tolerant term check
app.py                      Streamlit UI
tests/                      pytest
data/glossary_sample.csv    29 sample substances (public names, CAS numbers)
```

## Limits

- The sample glossary is for demonstration; check terms against your company's approved glossary before production use.
- The term check is a stem heuristic: it catches a missing or different term, not every grammatical error.
- `.docx` input is not supported in this demo; paste the text.
