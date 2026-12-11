"""Glossary loading: one row per chemical substance, translations for each target language."""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from pathlib import Path

LANGS = {"ru": "Russian", "uz": "Uzbek (Latin)"}
REQUIRED = ("id", "en", "ru", "uz")
DEFAULT_GLOSSARY = Path(__file__).resolve().parent.parent / "data" / "glossary_sample.csv"


@dataclass(frozen=True)
class Term:
    id: str
    en: str
    ru: str
    uz: str
    synonyms: tuple[str, ...] = field(default_factory=tuple)
    formula: str = ""
    cas: str = ""
    category: str = ""

    def target(self, lang: str) -> str:
        if lang not in LANGS:
            raise ValueError(f"unsupported language: {lang}")
        return getattr(self, lang)


class GlossaryError(ValueError):
    pass


def parse_glossary(text: str) -> list[Term]:
    """Parse glossary CSV text. Synonyms are separated by '|'."""
    reader = csv.DictReader(io.StringIO(text.lstrip("﻿")))
    missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
    if missing:
        raise GlossaryError(f"glossary is missing columns: {', '.join(missing)}")
    terms, seen = [], set()
    for n, row in enumerate(reader, start=2):
        vals = {k: (row.get(k) or "").strip() for k in ("id", "en", "ru", "uz", "synonyms", "formula", "cas", "category")}
        if not vals["en"]:
            continue
        if not vals["ru"] or not vals["uz"]:
            raise GlossaryError(f"line {n}: '{vals['en']}' needs both ru and uz translations")
        tid = vals["id"] or vals["en"].lower().replace(" ", "_")
        if tid in seen:
            raise GlossaryError(f"line {n}: duplicate id '{tid}'")
        seen.add(tid)
        syns = tuple(s.strip() for s in vals["synonyms"].split("|") if s.strip())
        terms.append(Term(tid, vals["en"], vals["ru"], vals["uz"], syns, vals["formula"], vals["cas"], vals["category"]))
    if not terms:
        raise GlossaryError("glossary has no terms")
    return terms


def load_glossary(path: str | Path = DEFAULT_GLOSSARY) -> list[Term]:
    return parse_glossary(Path(path).read_text(encoding="utf-8"))
