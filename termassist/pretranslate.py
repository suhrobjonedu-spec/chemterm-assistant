"""Pre-translation.

term_locked_draft  - offline: swaps every recognised substance for its approved target term,
                     so the translator starts from a draft where terminology is already fixed.
llm_translate      - OpenAI: full draft translation with the glossary terms injected as hard rules.
"""
from __future__ import annotations

import os

from .glossary import LANGS, Term
from .matcher import Match, unique_terms

DEFAULT_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")


def term_locked_draft(text: str, matches: list[Match], lang: str, mark: bool = True) -> str:
    """Replace matched spans (left to right). Fuzzy matches are replaced too: they are suggestions the UI shows."""
    out, pos = [], 0
    for m in sorted(matches, key=lambda m: m.start):
        out.append(text[pos:m.start])
        target = m.term.target(lang)
        if m.kind == "formula" or m.kind == "cas":
            target = m.surface  # formulas and CAS numbers stay as written
        out.append(f"[{target}]" if mark and m.kind not in ("formula", "cas") else target)
        pos = m.end
    out.append(text[pos:])
    return "".join(out)


def glossary_block(terms: list[Term], lang: str) -> str:
    lines = [f"- {t.en}" + (f" ({t.formula})" if t.formula else "") + f" => {t.target(lang)}" for t in terms]
    return "\n".join(lines)


def build_messages(text: str, matches: list[Match], lang: str) -> list[dict]:
    if lang not in LANGS:
        raise ValueError(f"unsupported language: {lang}")
    terms = unique_terms(matches)
    system = (
        "You are a technical translator for a chemical plant. Translate English engineering documents "
        f"into {LANGS[lang]}. Rules: 1) Use the approved glossary terms exactly, inflecting them only as the "
        "grammar requires. 2) Keep chemical formulas, CAS numbers, units and numbers unchanged. "
        "3) Do not add explanations. Return only the translation."
    )
    if lang == "uz":
        system += " Write Uzbek in the Latin alphabet."
    user = (f"Approved glossary:\n{glossary_block(terms, lang)}\n\n" if terms else "") + f"Text:\n{text}"
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def llm_translate(text: str, matches: list[Match], lang: str, *, api_key: str | None = None,
                  model: str = DEFAULT_MODEL, client=None) -> str:
    """Translate with OpenAI. `client` can be injected for tests."""
    if client is None:
        from openai import OpenAI  # imported lazily so offline mode needs no package or key

        key = api_key or os.environ.get("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY is not set")
        client = OpenAI(api_key=key)
    resp = client.chat.completions.create(model=model, temperature=0.1, messages=build_messages(text, matches, lang))
    return (resp.choices[0].message.content or "").strip()
