import streamlit as st
from pharma.ui_theme import apply_dna_background
from pharma.ui_sources_tab import render_sources_tab
from pharma.ui_compound_profile import render_compound_profile

st.set_page_config(page_title="PharmaScreen AI", layout="wide")
apply_dna_background()
st.title("PharmaScreen AI")

tab_rank, tab_sources = st.tabs(["Ranking & Reports", "Sources (PubChem / ChEMBL)"])

with tab_rank:
    st.info("Ranking & Reports view — connect your existing ranking/export panel here.")

with tab_sources:
    render_sources_tab("tab_sources")

# --- Phase 2 Compound Profile Inspector ---
with st.expander("Phase 2 — RDKit Compound Profile Inspector", expanded=False):
    _profile_smiles = st.text_input(
        "Inspect SMILES (canonicalization, formula & descriptors)",
        value="CC(=O)Oc1ccccc1C(=O)O",
        key="phase2_inspector_smiles",
    )
    _profile_label = st.text_input(
        "Compound label",
        value="Aspirin",
        key="phase2_inspector_label",
    )
    render_compound_profile(
        _profile_smiles,
        label=_profile_label or "Compound",
        strip_salts=True,
        key_prefix="phase2_inspector",
    )
