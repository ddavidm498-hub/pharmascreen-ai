from __future__ import annotations

import streamlit as st

from pharma.chemistry.descriptors import compute_descriptors, standardize_and_describe


def render_compound_profile(
    smiles: str,
    *,
    label: str = "Selected Compound",
    strip_salts: bool = True,
    key_prefix: str = "profile",
) -> None:
    """Render Phase 2 RDKit standardization, formula, and physicochemical metrics."""
    st.subheader(f"Compound Profile — {label}")

    cleaned = (smiles or "").strip()
    if not cleaned:
        st.info("Select a compound row or enter a SMILES string to inspect descriptors.")
        return

    use_strip = st.checkbox(
        "Strip salts (keep largest parent fragment)",
        value=strip_salts,
        key=f"{key_prefix}_strip_salts",
    )

    result = compute_descriptors(cleaned, strip_salts=use_strip)
    if not result.valid:
        st.error(f"SMILES validation failed: {result.error or 'Invalid structure'}")
        return

    record = standardize_and_describe(cleaned, strip_salts=use_strip)
    desc = result.descriptors

    st.caption(f"Formula: **{record.get('formula') or 'N/A'}**  |  Canonical SMILES: `{result.canonical_smiles}`")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Mol Wt", desc.get("mol_wt"))
    c2.metric("cLogP", desc.get("clogp"))
    c3.metric("TPSA", desc.get("tpsa"))
    c4.metric("QED", desc.get("qed"))

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("HBD", desc.get("hbd"))
    c6.metric("HBA", desc.get("hba"))
    c7.metric("Rot. Bonds", desc.get("rotatable_bonds"))
    c8.metric("Morgan Bits On", result.morgan_bits_on)
