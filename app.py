from ui_theme import apply_biolab_theme, render_feature_importance_chart
from pathlib import Path

import streamlit as st
import altair as alt
try:
    import joblib
except ImportError:  # pragma: no cover
    joblib = None

def _sanitize_pred_df(df):
    if df is None or getattr(df, "empty", True):
        return df
    out = df.copy()
    smiles_cols = [c for c in out.columns if c == "smiles" or str(c).startswith("smiles.")]
    if len(smiles_cols) > 1:
        merged = out[smiles_cols[0]]
        for col in smiles_cols[1:]:
            merged = merged.combine_first(out[col])
        out = out.drop(columns=smiles_cols)
        out.insert(0, "smiles", merged)
    drop_cols = [
        c for c in out.columns
        if str(c).startswith("Unnamed:") or str(c).startswith("extra_")
    ]
    if drop_cols:
        out = out.drop(columns=drop_cols, errors="ignore")
    return out

st.markdown(
    """
    <style>
    /* pharmascreen-dark-tables */
    [data-testid="stDataFrame"] { background: #0c121c !important; border-radius: 10px; }
    [data-testid="stExpander"] details { background: rgba(12, 18, 28, 0.88) !important; color: #e6edf3 !important; }
    [data-testid="stExpander"] summary { color: #f0f6fc !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

from pharma.ui_theme import apply_dna_background
from pharma.ui_sources_tab import render_sources_tab
from pharma.ui_compound_profile import render_compound_profile

apply_biolab_theme()
# st.set_page_config(page_title="PharmaScreen AI", layout="wide")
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

# --- Phase 3 Processed Endpoint Table ---
with st.expander("Phase 3 — Processed Endpoint Descriptors", expanded=False):
    _proc_csv = Path("data/processed/endpoint_dataset_descriptors.csv")
    if _proc_csv.exists():
            import pandas as pd
            _proc_df = pd.read_csv(_proc_csv)
            st.dataframe(_proc_df, use_container_width=True)
            _has_pred_df = "_pred_df" in locals() and isinstance(_pred_df, pd.DataFrame) and not _pred_df.empty
            if _has_pred_df:
                _smiles_col = next((c for c in ("chem_canonical_smiles", "smiles") if c in _pred_df.columns), None)
                if _smiles_col and "render_compound_profile" in globals():
                    _pred_col = "pred_baseline" if "pred_baseline" in _pred_df.columns else None
                    def _fmt_row(i):
                        val = _pred_df.at[i, _pred_col] if _pred_col else "n/a"
                        return f"Row {i} | pred={val}"
                    _p_idx = st.selectbox(
                        "Inspect scored compound",
                        options=list(_pred_df.index),
                        format_func=_fmt_row,
                        key="phase4_row_select",
                    )
                    render_compound_profile(
                        str(_pred_df.loc[_p_idx, _smiles_col] or ""),
                        label=f"Scored Row {_p_idx}",
                        strip_salts=True,
                        key_prefix="phase4_row_profile",
                    )
            else:
                st.info("Run scripts/predict_endpoints.py to generate batch predictions.")

    _model_file = Path("models/baseline_pipeline.joblib")
    if _model_file.exists():
        _bundle = joblib.load(_model_file)
        _pipe = _bundle["pipeline"] if isinstance(_bundle, dict) and "pipeline" in _bundle else _bundle
        _feats = _bundle.get("features") if isinstance(_bundle, dict) else None
        _est = _pipe.steps[-1][1] if hasattr(_pipe, "steps") else _pipe
        if hasattr(_est, "feature_importances_"):
            _imp = list(_est.feature_importances_)
            _names = _feats if _feats and len(_feats) == len(_imp) else [f"f_{i}" for i in range(len(_imp))]
            _imp_df = pd.DataFrame({"feature": _names, "importance": _imp}).set_index("feature").sort_values("importance", ascending=False)
            st.subheader("Baseline Feature Importance")
            render_feature_importance_chart(_imp_df, title="Baseline Feature Importance")

# --- Phase 4 Endpoint Predictions & Benchmarking ---

st.markdown(
    """
    <style>
    /* pharmascreen-contrast-v1 */
    [data-testid="stExpander"],
    [data-testid="stDataFrame"],
    [data-testid="stAlert"] {
        background: rgba(9, 16, 28, 0.94) !important;
        backdrop-filter: blur(8px);
        border-radius: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)
with st.expander("Phase 4 — Endpoint Predictions & Benchmarking", expanded=True):
    import json
    import pandas as pd
    _pred_candidates = [
        Path("data/processed/endpoint_dataset_predictions.csv"),
        Path("data/processed/predictions.csv"),
        Path("outputs/predictions.csv"),
        Path("reports/predictions.csv"),
    ]
    _pred_path = next((q for q in _pred_candidates if q.exists()), None)
    if _pred_path is not None:
        _p4_df = pd.read_csv(_pred_path)
        _pred_cols = [c for c in _p4_df.columns if c.lower().startswith(('pred', 'score', 'prob')) or 'pred' in c.lower()]
        _non_null_preds = int(_p4_df[_pred_cols].notna().any(axis=1).sum()) if _pred_cols else 0
        _c1, _c2, _c3 = st.columns(3)
        _c1.metric("Scored Rows", len(_p4_df))
        _c2.metric("Rows w/ Predictions", f"{_non_null_preds}/{len(_p4_df)}")
        _card_path = Path("docs/model_card_auto.json")
        _c3.metric("Model Card", "Ready" if _card_path.exists() else "Missing")
        _show_empty_cols = st.checkbox("Show all-null / None columns", value=False, key="phase4_show_null_cols")
        _view_df = _p4_df if _show_empty_cols else _p4_df.dropna(axis=1, how="all")
        st.dataframe(_view_df.head(25), use_container_width=True)
        _smiles_col = next((c for c in ("chem_canonical_smiles", "smiles", "canonical_smiles") if c in _p4_df.columns), None)
        if _smiles_col and "render_compound_profile" in globals():
            _pred_col = next((c for c in ("pred_baseline", "prediction", "pred") if c in _p4_df.columns), (_pred_cols[0] if _pred_cols else None))
            _p_idx = st.selectbox(
            "Inspect scored compound",
            options=list(_p4_df.index),
            format_func=lambda i: f"Row {i} | {_pred_col}={_p4_df.at[i, _pred_col]}" if _pred_col else f"Row {i}",
            key="phase4_row_select",
            )
            render_compound_profile(
            str(_p4_df.loc[_p_idx, _smiles_col] or ""),
            label=f"Scored Row {_p_idx}",
            strip_salts=True,
            key_prefix="phase4_row_profile",
            )
    else:
        st.info("No predictions CSV found yet. Run scripts/predict_endpoints.py to populate Phase 4.")
