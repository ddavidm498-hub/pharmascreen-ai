from ui_theme import apply_biolab_theme, render_feature_importance_chart
from pathlib import Path

import streamlit as st
import altair as alt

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
        _smiles_col = next((c for c in ("chem_canonical_smiles", "smiles") if c in _proc_df.columns), None)
        if _smiles_col:
            _idx = st.selectbox(
                "Inspect processed row",
                options=list(_proc_df.index),
                format_func=lambda i: f"Row {i} | valid={_proc_df.loc[i, 'chem_is_valid'] if 'chem_is_valid' in _proc_df.columns else '?'} | {_proc_df.loc[i, 'chem_formula'] if 'chem_formula' in _proc_df.columns else ''}",
                key="phase3_row_select",
            )
            render_compound_profile(
                str(_proc_df.loc[_idx, _smiles_col] or ""),
                label=f"Row {_idx}",
                strip_salts=True,
                key_prefix="phase3_row_profile",
            )
    else:
        st.info("Run scripts/enrich_endpoints.py to generate processed descriptors.")

    # --- Phase 3 Baseline Readout ---
    import json
    st.divider()
    st.subheader("Baseline Metrics & Model Card")
    _metrics_path = Path("artifacts/baseline_metrics.json")
    _card_path = Path("docs/model_card_baseline.json")

    _metrics = json.loads(_metrics_path.read_text(encoding="utf-8-sig")) if _metrics_path.exists() else None
    _card = json.loads(_card_path.read_text(encoding="utf-8-sig")) if _card_path.exists() else None

    if _metrics:
        c1, c2, c3 = st.columns(3)
        c1.metric("Valid Rows", _metrics.get("valid_rows", "—"))
        c2.metric("Target", _metrics.get("target_column") or "none")
        if "cv_r2_mean" in _metrics:
            c3.metric("CV R²", f"{_metrics['cv_r2_mean']} ± {_metrics.get('cv_r2_std', 0)}")
        elif "cv_accuracy_mean" in _metrics:
            c3.metric("CV Acc", f"{_metrics['cv_accuracy_mean']} ± {_metrics.get('cv_accuracy_std', 0)}")
        else:
            c3.metric("Status", _metrics.get("status", "ready"))
        with st.expander("baseline_metrics.json", expanded=False):
            st.json(_metrics)
    else:
        st.caption("No artifacts/baseline_metrics.json yet — run scripts/fit_baseline_model.py.")

    if _card:
        with st.expander("model_card_baseline.json", expanded=False):
            st.json(_card)



    # --- Phase 4 Export & Feature Importance ---
    import joblib
    st.divider()
    _pred_file = Path("data/processed/endpoint_dataset_predictions.csv")
    if _pred_file.exists():

        # --- Phase 4 Model Delta Chart ---
        if "_pred_df" not in locals() or _pred_df is None:
            _pred_path = Path("data/processed/endpoint_dataset_predictions.csv")
            _pred_df = pd.read_csv(_pred_path) if _pred_path.exists() else None
            if isinstance(_pred_df, pd.DataFrame) and "pred_delta" in _pred_df.columns:
                import altair as alt
            _delta_df = _pred_df.reset_index().rename(columns={"index": "row"})
            _delta_df["row_label"] = _delta_df["compound_id"].astype(str) if "compound_id" in _delta_df.columns else _delta_df["row"].astype(str)
            _delta_chart = (
                alt.Chart(_delta_df.head(40))
                .mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
                .encode(
                    x=alt.X("row_label:N", sort=None, title="Compound", axis=alt.Axis(labelColor="#cbd5e1", labelAngle=-35)),
                    y=alt.Y("pred_delta:Q", title="Delta (cand - base)", axis=alt.Axis(labelColor="#94a3b8", gridColor="rgba(148,163,184,0.14)")),
                    color=alt.condition(
                        alt.datum.pred_delta >= 0,
                        alt.value("#00f5d4"),
                        alt.value("#f43f5e"),
                    ),
                    tooltip=["row_label:N", alt.Tooltip("pred_delta:Q", format=".4f")],
                )
                .properties(height=240, background="transparent", title=alt.TitleParams("Model Disagreement (candidate - baseline)", color="#f8fafc", anchor="start"))
                .configure_view(strokeWidth=0, fill="#0b1322")
            )
            st.altair_chart(_delta_chart, use_container_width=True)

            st.download_button(
            label="Download predictions CSV",
            data=_pred_file.read_bytes(),
            file_name="endpoint_dataset_predictions.csv",
            mime="text/csv",
            key="phase4_download_csv",
        )

    _model_file = Path("models/baseline_pipeline.joblib")
    if _model_file.exists():
        _bundle = joblib.load(_model_file)
        _pipe = _bundle["pipeline"] if isinstance(_bundle, dict) and "pipeline" in _bundle else _bundle
        _feats = _bundle.get("features") if isinstance(_bundle, dict) else None
        _est = _pipe.steps[-1][1] if hasattr(_pipe, "steps") else _pipe
        if hasattr(_est, "feature_importances_"):
            import pandas as pd
            _imp = list(_est.feature_importances_)
            _names = _feats if _feats and len(_feats) == len(_imp) else [f"f_{i}" for i in range(len(_imp))]
            _imp_df = pd.DataFrame({"feature": _names, "importance": _imp}).set_index("feature").sort_values("importance", ascending=False)
            st.subheader("Baseline Feature Importance")
            render_feature_importance_chart(_imp_df, title="Baseline Feature Importance")

    # --- Phase 4 Candidate Model Comparison ---
    import json
    _cmp_file = Path("artifacts/model_comparison.json")
    if _cmp_file.exists():
        st.divider()
        st.subheader("Candidate Model Comparison")
        _cmp = json.loads(_cmp_file.read_text(encoding="utf-8-sig"))
        _cands = _cmp.get("candidates") or {}
        if _cands:
            import pandas as pd
            _cmp_df = pd.DataFrame.from_dict(_cands, orient="index")
            st.dataframe(_cmp_df, width="stretch")
        st.caption(
            f"Target: {_cmp.get('target_column') or 'none'} | "
            f"Best: {_cmp.get('best_candidate') or _cmp.get('status', 'n/a')} | "
            f"Morgan FP: {_cmp.get('morgan_available', False)}"
        )

        # --- Phase 4 Model Cards ---
        for _card_name in ("model_card_baseline.json", "model_card_candidate.json"):
            _cp = Path("docs") / _card_name
            if _cp.exists():
                with st.expander(_card_name, expanded=False):
                    st.json(json.loads(_cp.read_text(encoding="utf-8-sig")))

        with st.expander("model_comparison.json", expanded=False):
            st.json(_cmp)



# --- Phase 4 Batch Predictions ---
with st.expander("Phase 4 — Batch Predictions", expanded=False):

    # --- Phase 4 Live Fetch & Re-Score ---
    import subprocess, sys
    with st.form("phase4_fetch_form"):
        _cids = st.text_input("PubChem CIDs", value="2244,3672,5090,2519,4091")
        _chembl_n = st.number_input("ChEMBL limit", min_value=0, max_value=50, value=10, step=5)
        _run_fetch = st.form_submit_button("Fetch & Re-Score Batch")
    if _run_fetch:
        _env = dict(**__import__("os").environ, PYTHONPATH=str(Path.cwd()))
        with st.spinner("Fetching PubChem/ChEMBL, enriching descriptors, and scoring..."):
            _res = subprocess.run(
                [
                    sys.executable,
                    "scripts/fetch_and_score.py",
                    "--cids",
                    _cids,
                    "--chembl-limit",
                    str(int(_chembl_n)),
                ],
                env=_env,
                capture_output=True,
                text=True,
                check=False,
            )
        if _res.returncode == 0:
            st.success(_res.stdout.strip() or "Batch updated and rescored.")
            st.rerun()
        else:
            st.error(_res.stderr.strip() or "Fetch & score failed.")

    import json
    import joblib
    import pandas as pd

    _pred_csv = Path("data/processed/endpoint_dataset_predictions.csv")
    if _pred_csv.exists():
        _pred_df = pd.read_csv(_pred_csv)

        # --- Phase 4 Assay Coverage Strip ---
        _assay_cols = [c for c in ("assay_pic50", "assay_active", "pred_baseline", "pred_candidate", "pred_delta") if c in _pred_df.columns]
        if _assay_cols:
            _m_cols = st.columns(len(_assay_cols))
            for _col_ui, _col_name in zip(_m_cols, _assay_cols):
                _non_null = int(_pred_df[_col_name].notna().sum())
                _mean_val = _pred_df[_col_name].mean()
                _col_ui.metric(
                    label=f"{_col_name} (n={_non_null})",
                    value=f"{_mean_val:.3f}" if pd.api.types.is_numeric_dtype(_pred_df[_col_name]) and _non_null else "n/a",
                )

                # --- Phase 8 Sparse Legacy Column Toggle ---
_show_legacy_cols = st.checkbox('Show sparse label/group columns', value=True, key='show_legacy_label_group')
_display_df = _sanitize_pred_df(_pred_df)
if not _show_legacy_cols and _display_df is not None:
    _display_df = _display_df.drop(columns=[c for c in ('label', 'group') if c in _display_df.columns], errors='ignore')
st.dataframe(_display_df, width="stretch")
        st.download_button(
            label="Download predictions CSV",
            data=_pred_csv.read_bytes(),
            file_name="endpoint_dataset_predictions.csv",
            mime="text/csv",
            key="phase4_download_csv_L210",
        )
        _smiles_col = next((c for c in ("chem_canonical_smiles", "smiles") if c in _pred_df.columns), None)
        if _smiles_col and "render_compound_profile" in globals():
            _p_idx = st.selectbox(
                "Inspect scored compound",
                options=list(_pred_df.index),
                format_func=lambda i: f"Row {i} | pred={_pred_df.loc[i, 'pred_baseline'] if 'pred_baseline' in _pred_df.columns else 'n/a'}",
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
