from types import SimpleNamespace

import pytest

from termassist import build_messages, check_terms, coverage, find_terms, llm_translate, load_glossary, parse_glossary, term_locked_draft, unique_terms
from termassist.glossary import GlossaryError

G = load_glossary()


def kinds(text):
    return [(m.surface, m.term.id, m.kind) for m in find_terms(text, G)]


def test_glossary_loads_with_both_languages():
    assert len(G) >= 25
    assert all(t.ru and t.uz for t in G)


def test_name_plural_and_hyphen_variants():
    assert ("ammonium nitrates", "ammonium_nitrate", "name") in kinds("Store ammonium nitrates dry.")
    assert ("Nitric-acid", "nitric_acid", "name") in kinds("Nitric-acid tank")


def test_longest_match_wins():
    # "aqueous ammonia" is ammonia water, not the substance ammonia
    assert kinds("Aqueous ammonia is fed") == [("Aqueous ammonia", "ammonia_water", "synonym")]


def test_qualifier_words_stay_in_the_draft():
    text = "Weak nitric acid is fed"
    assert term_locked_draft(text, find_terms(text, G), "ru") == "Weak [азотная кислота] is fed"


def test_formula_and_cas_and_case_sensitive_abbreviation():
    k = kinds("Feed NH3 and NaOH (CAS 1310-73-2). AN is blended; an operator checks it.")
    assert ("NH3", "ammonia", "formula") in k
    assert ("1310-73-2", "sodium_hydroxide", "cas") in k
    assert ("AN", "ammonium_nitrate", "synonym") in k
    assert not any(s == "an" for s, _, _ in k)


def test_formula_not_found_inside_longer_formula():
    ids = [i for _, i, _ in kinds("Measure N2O and H2SO4 levels")]
    assert ids == ["nitrous_oxide", "sulfuric_acid"]


def test_formula_in_brackets_and_inside_urea_formula():
    k = kinds("Caustic soda (NaOH); urea CO(NH2)2")
    assert ("NaOH", "sodium_hydroxide", "formula") in k
    assert ("CO(NH2)2", "urea", "formula") in k
    assert not any(i == "carbon_monoxide" for _, i, _ in k)


def test_fuzzy_typo_suggestion():
    m = [x for x in find_terms("to form amonium nitrate solution", G) if x.kind == "fuzzy"]
    assert m and m[0].term.id == "ammonium_nitrate" and 0.86 <= m[0].score < 1


def test_no_fuzzy_false_positive_on_plain_words():
    assert find_terms("The operator opened the valve and waited.", G) == []


def test_term_locked_draft_ru_and_uz():
    text = "Ammonia (NH3) and urea"
    m = find_terms(text, G)
    assert term_locked_draft(text, m, "ru") == "[аммиак] (NH3) and [карбамид]"
    assert term_locked_draft(text, m, "uz", mark=False) == "ammiak (NH3) and karbamid"


def test_qa_handles_inflection():
    an = next(t for t in G if t.id == "ammonium_nitrate")
    ok = check_terms("Раствор аммиачной селитры подают в башню.", [an], "ru")
    bad = check_terms("Раствор нитрата аммония подают в башню.", [an], "ru")
    assert ok[0].found and not bad[0].found
    assert coverage(ok + bad) == 50.0
    assert check_terms("Ammiakli selitrani quriting.", [an], "uz")[0].found


def test_prompt_contains_glossary_rules():
    text = "Caustic soda tank"
    msgs = build_messages(text, find_terms(text, G), "uz")
    assert "Latin alphabet" in msgs[0]["content"]
    assert "sodium hydroxide (NaOH) => natriy gidroksid" in msgs[1]["content"]


def test_llm_translate_uses_injected_client():
    seen = {}

    class Fake:
        class chat:
            class completions:
                @staticmethod
                def create(**kw):
                    seen.update(kw)
                    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=" Аммиак "))])

    text = "Ammonia"
    out = llm_translate(text, find_terms(text, G), "ru", client=Fake, model="test-model")
    assert out == "Аммиак" and seen["model"] == "test-model"


def test_bad_glossary_is_rejected():
    with pytest.raises(GlossaryError):
        parse_glossary("id,en,ru\nx,ammonia,аммиак\n")
    with pytest.raises(GlossaryError):
        parse_glossary("id,en,ru,uz\na,ammonia,аммиак,\n")


def test_unique_terms_keeps_first_order():
    m = find_terms("urea, ammonia, urea", G)
    assert [t.id for t in unique_terms(m)] == ["urea", "ammonia"]
