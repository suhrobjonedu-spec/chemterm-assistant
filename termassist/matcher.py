"""Find glossary substances in English source text.

Match kinds, strongest first:
  name     - the glossary's English name (plural and hyphen/space variants allowed)
  synonym  - a listed synonym or abbreviation (abbreviations are case-sensitive)
  formula  - a chemical formula such as NH4NO3 (case-sensitive)
  cas      - a CAS registry number such as 6484-52-2
  fuzzy    - a likely misspelling of a name or synonym ("amonium nitrate")
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from .glossary import Term

KIND_RANK = {"name": 0, "synonym": 1, "formula": 2, "cas": 3, "fuzzy": 4}
FUZZY_MIN_SCORE = 0.86
FUZZY_MIN_LEN = 6


@dataclass(frozen=True)
class Match:
    term: Term
    start: int
    end: int
    surface: str
    kind: str
    score: float = 1.0


def _phrase_pattern(phrase: str) -> str:
    """'ammonium nitrate' -> words joined by space or hyphen, optional plural on the last word."""
    words = [re.escape(w) for w in re.split(r"[\s\-]+", phrase.strip()) if w]
    body = r"[\s\-]+".join(words)
    return rf"(?<![\w-]){body}(?:e?s)?(?![\w-])"


def _is_abbreviation(s: str) -> bool:
    return len(s) <= 5 and s.isupper()


def _patterns(terms: list[Term]):
    """Yield (compiled regex, term, kind) for every surface form."""
    for t in terms:
        yield re.compile(_phrase_pattern(t.en), re.IGNORECASE), t, "name"
        for s in t.synonyms:
            flags = 0 if _is_abbreviation(s) else re.IGNORECASE
            yield re.compile(_phrase_pattern(s), flags), t, "synonym"
        if t.formula:
            yield re.compile(rf"(?<!\w){re.escape(t.formula)}(?!\w)"), t, "formula"
        if t.cas:
            yield re.compile(rf"(?<![\d-]){re.escape(t.cas)}(?![\d-])"), t, "cas"


def _select(cands: list[Match]) -> list[Match]:
    """Keep non-overlapping matches: longer span wins, then stronger kind."""
    cands.sort(key=lambda m: (-(m.end - m.start), KIND_RANK[m.kind], m.start))
    taken: list[Match] = []
    for m in cands:
        if all(m.end <= k.start or m.start >= k.end for k in taken):
            taken.append(m)
    return sorted(taken, key=lambda m: m.start)


def _fuzzy(text: str, terms: list[Term], covered: list[Match]) -> list[Match]:
    """Compare 1-3 word windows that are not already matched against names and synonyms."""
    surfaces = [(t.en.lower(), t) for t in terms] + [(s.lower(), t) for t in terms for s in t.synonyms if not _is_abbreviation(s)]
    tokens = [(m.start(), m.end(), m.group()) for m in re.finditer(r"[A-Za-z][A-Za-z\-]*", text)]
    out: list[Match] = []
    for n in (3, 2, 1):
        for i in range(len(tokens) - n + 1):
            s, e = tokens[i][0], tokens[i + n - 1][1]
            if any(not (e <= c.start or s >= c.end) for c in covered + out):
                continue
            window = re.sub(r"[\s\-]+", " ", text[s:e].lower())
            if len(window) < FUZZY_MIN_LEN:
                continue
            best, best_t = 0.0, None
            for surf, t in surfaces:
                if abs(len(surf) - len(window)) > 3:
                    continue
                r = SequenceMatcher(None, window, surf).ratio()
                if r > best:
                    best, best_t = r, t
            if best_t and FUZZY_MIN_SCORE <= best < 1.0:
                out.append(Match(best_t, s, e, text[s:e], "fuzzy", round(best, 2)))
    return out


def find_terms(text: str, terms: list[Term], fuzzy: bool = True) -> list[Match]:
    cands = [Match(t, m.start(), m.end(), m.group(), kind) for rx, t, kind in _patterns(terms) for m in rx.finditer(text)]
    exact = _select(cands)
    if not fuzzy:
        return exact
    return sorted(exact + _fuzzy(text, terms, exact), key=lambda m: m.start)


def unique_terms(matches: list[Match]) -> list[Term]:
    seen, out = set(), []
    for m in matches:
        if m.term.id not in seen:
            seen.add(m.term.id)
            out.append(m.term)
    return out
