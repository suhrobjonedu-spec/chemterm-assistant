"""ChemTerm Assistant: glossary-driven term suggestions and pre-translation (EN -> RU / UZ)."""
from .glossary import LANGS, Term, load_glossary, parse_glossary
from .matcher import Match, find_terms, unique_terms
from .pretranslate import build_messages, llm_translate, term_locked_draft
from .qa import check_terms, coverage

__all__ = ["LANGS", "Term", "Match", "load_glossary", "parse_glossary", "find_terms", "unique_terms",
           "term_locked_draft", "build_messages", "llm_translate", "check_terms", "coverage"]
