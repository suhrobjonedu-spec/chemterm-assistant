"""ChemTerm Assistant - Streamlit UI.  Run: streamlit run app.py"""
import html
import io
import csv

import streamlit as st

from termassist import LANGS, check_terms, coverage, find_terms, llm_translate, load_glossary, parse_glossary, term_locked_draft, unique_terms
from termassist.glossary import GlossaryError
from termassist.pretranslate import DEFAULT_MODEL

SAMPLE = """Before start-up of the neutralizer, check that the ammonia (NH3) line is purged with nitrogen gas.
Weak nitric acid is fed to the neutralizer, where it reacts with gaseous ammonia to form amonium nitrate solution.
The solution is concentrated and sent to the prilling tower. Off-gases containing nitrous oxide and NO2 are routed to the abatement unit.
Caustic soda (CAS 1310-73-2) is used to adjust pH of the demin water. Urea and AN are blended to produce UAN."""

KIND_LABEL = {"name": "exact", "synonym": "synonym / abbreviation", "formula": "formula", "cas": "CAS number", "fuzzy": "possible typo"}
KIND_COLOR = {"name": "#d8f3dc", "synonym": "#dbeafe", "formula": "#ede9fe", "cas": "#fef3c7", "fuzzy": "#fde2e4"}

st.set_page_config(page_title="ChemTerm Assistant", page_icon="⚗️", layout="wide")
st.markdown("""<style>
.src{line-height:1.9;font-size:15px;border:1px solid #e5e5e5;border-radius:10px;padding:14px 16px;background:#fff}
.src mark{border-radius:5px;padding:1px 4px;}
.legend span{display:inline-block;margin-right:10px;font-size:12px;padding:2px 8px;border-radius:6px}
</style>""", unsafe_allow_html=True)

st.title("ChemTerm Assistant")
st.caption("Glossary-driven term suggestions and pre-translation for chemical-plant documents · English → Russian / Uzbek")

with st.sidebar:
    lang = st.radio("Target language", list(LANGS), format_func=lambda k: LANGS[k], horizontal=True)
    mode = st.radio("Pre-translation", ["Offline: term-locked draft", "OpenAI: full draft"],
                    help="Offline needs no key: approved terms are inserted into the source text. OpenAI translates the whole text with the glossary as hard rules.")
    api_key, model = None, DEFAULT_MODEL
    if mode.startswith("OpenAI"):
        api_key = st.text_input("OpenAI API key", type="password", help="Used only for this session; never stored. Or set OPENAI_API_KEY.")
        model = st.text_input("Model", value=DEFAULT_MODEL)
    st.divider()
    up = st.file_uploader("Your glossary (CSV)", type="csv", help="Columns: id, en, synonyms (| separated), formula, cas, ru, uz, category")
    fuzzy = st.toggle("Suggest fixes for misspelled names", value=True)

try:
    terms = parse_glossary(up.getvalue().decode("utf-8")) if up else load_glossary()
except (GlossaryError, UnicodeDecodeError) as e:
    st.error(f"Glossary problem: {e}")
    st.stop()
st.sidebar.caption(f"{len(terms)} substances in the glossary")

text = st.text_area("English source text", value=SAMPLE, height=170)
if not text.strip():
    st.info("Paste English text to analyse.")
    st.stop()

matches = find_terms(text, terms, fuzzy=fuzzy)
found = unique_terms(matches)

# --- highlighted source -------------------------------------------------------
parts, pos = [], 0
for m in matches:
    parts.append(html.escape(text[pos:m.start]))
    tip = html.escape(f"{m.term.en} → {m.term.target(lang)} ({KIND_LABEL[m.kind]})")
    parts.append(f'<mark title="{tip}" style="background:{KIND_COLOR[m.kind]}">{html.escape(m.surface)}</mark>')
    pos = m.end
parts.append(html.escape(text[pos:]))
st.markdown('<div class="legend">' + "".join(f'<span style="background:{KIND_COLOR[k]}">{v}</span>' for k, v in KIND_LABEL.items()) + "</div>", unsafe_allow_html=True)
st.markdown('<div class="src">' + "".join(parts).replace("\n", "<br>") + "</div>", unsafe_allow_html=True)

c1, c2, c3 = st.columns(3)
c1.metric("Substances found", len(found))
c2.metric("Mentions", len(matches))
c3.metric("Possible typos", sum(m.kind == "fuzzy" for m in matches))

# --- suggestions table ----------------------------------------------------------
st.subheader("Term suggestions")
rows = [{"In text": m.surface, "Glossary term": m.term.en, LANGS[lang]: m.term.target(lang), "Formula": m.term.formula,
         "CAS": m.term.cas, "Match": KIND_LABEL[m.kind] + (f" ({m.score:.0%})" if m.kind == "fuzzy" else "")} for m in matches]
if rows:
    st.dataframe(rows, use_container_width=True, hide_index=True)
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    st.download_button("Download suggestions (CSV)", buf.getvalue().encode("utf-8-sig"), f"term_suggestions_{lang}.csv", "text/csv")
else:
    st.write("No glossary substances found.")

# --- pre-translation --------------------------------------------------------------
st.subheader("Pre-translation")
if mode.startswith("Offline"):
    st.caption("Approved terms are inserted in [brackets]; the translator finishes the sentence around them.")
    st.text_area("Term-locked draft", term_locked_draft(text, matches, lang), height=170)
else:
    if st.button("Translate with OpenAI", type="primary"):
        try:
            with st.spinner("Translating..."):
                st.session_state["mt"] = llm_translate(text, matches, lang, api_key=api_key or None, model=model)
        except Exception as e:  # show the API's own message (missing key, quota, model name)
            st.error(f"Translation failed: {e}")
    if "mt" in st.session_state:
        out = st.text_area("Draft translation", st.session_state["mt"], height=190)
        checks = check_terms(out, found, lang)
        st.metric("Glossary terms used correctly", f"{coverage(checks)}%")
        for c in checks:
            st.write(("✅ " if c.found else "⚠️ ") + f"**{c.term.en}** → {c.expected}" + ("" if c.found else "  — not found in the draft, check this term"))

st.divider()
st.caption("Demo re-implementation with a public sample glossary. The original tool and its data stayed with the employer.")
