from __future__ import annotations
from pharma.sources.chembl import fetch_chembl_by_id

_RENDER_SEQ = 0


import json
import pandas as pd
import streamlit as st

from pharma.sources import (
    SourceRecord,
    cache_records,
    fetch_chembl_molecule,
    fetch_pubchem_by_cid,
    fetch_pubchem_by_name,
)


def _records_to_frame(records: list[SourceRecord]) -> pd.DataFrame:
    rows = []
    for r in records:
        extra = getattr(r, 'extra', None) or getattr(r, 'metadata', None) or (r.get('metadata') or r.get('extra') if isinstance(r, dict) else {}) or {}
        rows.append(
            {
                "compound_id": r.compound_id,
                "name": r.name,
                "source": r.source,
                "inchikey": r.inchikey,
                "raw_smiles": r.raw_smiles,
                "formula": extra.get("formula"),
                "mw": extra.get("mw") or extra.get("mw_freebase"),
                "max_phase": extra.get("max_phase"),
                "source_uri": r.source_uri,
                "retrieved_at": r.retrieved_at,
            }
        )
    return pd.DataFrame(rows)


def render_sources_tab(tab_key: str = "sources", *args, **kwargs) -> None:
    global _RENDER_SEQ
    _RENDER_SEQ = globals().get('_RENDER_SEQ', 0) + 1
    # __dedupe_run_tag__
    _mount_idx = st.session_state.get('_sources_mount_idx', 0)
    st.session_state['_sources_mount_idx'] = _mount_idx + 1
    _run_tag = f'sources_tab_{_mount_idx}'
    st.subheader("External Source Lookup (PubChem & ChEMBL)")
    st.caption("Fetches records with provenance metadata and caches them locally without altering tracked repo files.")

    st.session_state.setdefault("external_source_records", [])
    records: list[SourceRecord] = st.session_state["external_source_records"]

    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown("#### PubChem")
        mode = st.radio("Lookup by", ["CID", "Name"], horizontal=True, key=f"sources_pubchem_mode_{_run_tag}")
        if mode == "CID":
            cid_val = st.number_input("PubChem CID", min_value=1, value=2244, step=1, key=f"pubchem_cid_{_run_tag}")
            if st.button("Fetch PubChem CID", key=f"btn_pubchem_cid_{_run_tag}"):
                try:
                    rec = fetch_pubchem_by_cid(int(cid_val))
                    records.append(rec)
                    st.success(f"Fetched {rec.compound_id} ({rec.name})")
                except Exception as exc:
                    st.error(f"PubChem lookup failed: {exc}")
        else:
            name_val = st.text_input("Compound name", value="aspirin", key=f"pubchem_name_{_run_tag}")
            if st.button("Fetch PubChem Name", key=f"btn_pubchem_name_{_run_tag}"):
                try:
                    rec = fetch_pubchem_by_name(name_val)
                    records.append(rec)
                    st.success(f"Fetched {rec.compound_id} ({rec.name})")
                except Exception as exc:
                    st.error(f"PubChem lookup failed: {exc}")

    with col_right:
        st.markdown("#### ChEMBL")
        chembl_val = st.text_input("ChEMBL Molecule ID", value="CHEMBL25", key=f"chembl_id_{_run_tag}")
        if st.button("Fetch ChEMBL ID", key=f"btn_chembl_id_{_run_tag}"):
            try:
                rec = fetch_chembl_by_id(chembl_val)
            except Exception as exc:
                st.warning(f"ChEMBL lookup failed: {exc}")
                rec = None
            if rec:
                records = st.session_state.setdefault("external_source_records", [])
                if not isinstance(records, list):
                    records = list(records)
                records.append(rec)
                st.session_state["external_source_records"] = records
                st.rerun()
            else:
                st.warning(f"No ChEMBL record returned for {chembl_val!r}.")
    if not records:
        st.info("No external records fetched yet in this session.")
        return

    df = _records_to_frame(records)
    st.dataframe(df, width="stretch", hide_index=True)

    action_col1, action_col2, action_col3 = st.columns(3)
    with action_col1:
        if st.button("Save to data/cache", key=f"btn_cache_sources_{_run_tag}"):
            out_path = cache_records(records, cache_dir="data/cache", tag="streamlit_lookup")
            st.success(f"Cached to {out_path}")
    with action_col2:
        payload = json.dumps([r.to_dict() if hasattr(r, "to_dict") else dict(r) for r in records], indent=2)
        st.download_button(
            "Download JSON",
            data=payload,
            file_name="external_sources_lookup.json",
            mime="application/json",
            key=f"btn_dl_sources_json_{_run_tag}",
        )
    with action_col3:
        if st.button("Clear Session Results", key=f"btn_clear_sources_{_run_tag}"):
            st.session_state["external_source_records"] = []
            st.rerun()

    render_sources_tab()
    from pharma.ui_sources_tab import render_sources_tab

tab_catalogue, tab_sources = st.tabs(["Compound Catalogue", "Sources (PubChem / ChEMBL)"])
with tab_catalogue:
    # existing search, dataframe, and profile inspector
    ...
with tab_sources:
    render_sources_tab()
    from pharma.ui_sources_tab import render_sources_tab

tab_catalogue, tab_sources = st.tabs(["Compound Catalogue", "Sources (PubChem / ChEMBL)"])
with tab_catalogue:
    # existing search input, dataframe, and profile inspector
    ...
with tab_sources:
    render_sources_tab()
