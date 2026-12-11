"""CLI: python -m termassist --lang ru "Ammonium nitrate (NH4NO3) is stored ..." """
import argparse
import sys

from . import find_terms, load_glossary, term_locked_draft


def main() -> None:
    p = argparse.ArgumentParser(description="Suggest approved RU/UZ terms for chemical substances in English text.")
    p.add_argument("text", nargs="?", help="English text (default: read stdin)")
    p.add_argument("--lang", choices=["ru", "uz"], default="ru")
    p.add_argument("--glossary", help="CSV glossary (default: data/glossary_sample.csv)")
    a = p.parse_args()
    text = a.text if a.text is not None else sys.stdin.read()
    terms = load_glossary(a.glossary) if a.glossary else load_glossary()
    matches = find_terms(text, terms)
    for m in matches:
        extra = f" (did you mean '{m.term.en}'? {m.score:.0%})" if m.kind == "fuzzy" else ""
        print(f"{m.surface!r:32} -> {m.term.target(a.lang):32} [{m.kind}]{extra}")
    print("\nDraft:\n" + term_locked_draft(text, matches, a.lang))


if __name__ == "__main__":
    main()
