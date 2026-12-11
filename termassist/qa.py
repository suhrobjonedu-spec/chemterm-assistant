"""Terminology check on a finished translation.

Russian and Uzbek inflect nouns ("аммиачная селитра" -> "аммиачной селитры", "ammiak" -> "ammiakni"),
so an exact string search would fail. Each word of the approved term is reduced to a stem prefix and
the translation must contain the stems in order. A heuristic, but it catches a wrong or missing term.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .glossary import Term

_WORD = re.compile(r"[^\W\d_]+(?:[\-'ʻʼ‘’][^\W\d_]+)*|\d+", re.UNICODE)


def _stem(word: str) -> str:
    w = word.lower()
    return w if len(w) <= 4 else w[: max(4, len(w) - 2)]


@dataclass(frozen=True)
class TermCheck:
    term: Term
    expected: str
    found: bool


def term_found(translation: str, expected: str) -> bool:
    stems = [_stem(w) for w in _WORD.findall(expected)]
    words = [w.lower() for w in _WORD.findall(translation)]
    for i in range(len(words) - len(stems) + 1):
        if all(words[i + j].startswith(s) for j, s in enumerate(stems)):
            return True
    return False


def check_terms(translation: str, terms: list[Term], lang: str) -> list[TermCheck]:
    return [TermCheck(t, t.target(lang), term_found(translation, t.target(lang))) for t in terms]


def coverage(checks: list[TermCheck]) -> float:
    return 100.0 if not checks else round(100 * sum(c.found for c in checks) / len(checks), 1)
