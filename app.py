import streamlit as st
from pharma.ui_theme import apply_dna_background
from pharma.ui_sources_tab import render_sources_tab

st.set_page_config(page_title="PharmaScreen AI", layout="wide")
apply_dna_background()
st.title("PharmaScreen AI")

tab_rank, tab_sources = st.tabs(["Ranking & Reports", "Sources (PubChem / ChEMBL)"])

with tab_rank:
    st.info("Ranking & Reports view — connect your existing ranking/export panel here.")

with tab_sources:
    render_sources_tab("tab_sources")
