from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

DATA_PATH = Path("data/processed/endpoint_dataset_descriptors.csv")
OUT_REPORT = Path("artifacts/model_comparison.json")
OUT_BEST = Path("models/candidate_gb_pipeline.joblib")

DESCRIPTOR_FEATURES = [
    "chem_mw",
    "chem_clogp",
    "chem_tpsa",
    "chem_hbd",
    "chem_hba",
    "chem_qed",
    "chem_morgan_bits_on",
]


def detect_target(df: pd.DataFrame, explicit: str | None) -> str | None:
    if explicit:
        if explicit in df.columns:
            return explicit
        raise ValueError(f"Target column '{explicit}' not found in columns: {list(df.columns)}")
    for col in ("label", "target", "active", "activity", "endpoint", "y", "pic50", "pIC50"):
        if col in df.columns:
            return col
    return None


def build_morgan_matrix(df: pd.DataFrame, n_bits: int = 256, radius: int = 2) -> np.ndarray | None:
    smiles_col = next((c for c in ("chem_canonical_smiles", "smiles") if c in df.columns), None)
    if not smiles_col:
        return None
    try:
        from rdkit import Chem
        from rdkit.Chem import AllChem
    except ImportError:
        return None

    fps: list[np.ndarray] = []
    for smi in df[smiles_col].fillna(""):
        mol = Chem.MolFromSmiles(str(smi))
        if mol is None:
            fps.append(np.zeros(n_bits, dtype=np.float32))
        else:
            fp = AllChem.GetMorganFingerprintAsBitVect(mol, radius, nBits=n_bits)
            arr = np.zeros((n_bits,), dtype=np.float32)
            AllChem.DataStructs.ConvertToNumpyArray(fp, arr)
            fps.append(arr)
    return np.vstack(fps) if fps else None


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark Gradient Boosting and Morgan-feature candidates.")
    parser.add_argument("--target", default=None, help="Optional target column name")
    args = parser.parse_args()

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Missing {DATA_PATH}. Run scripts/enrich_endpoints.py first.")

    df = pd.read_csv(DATA_PATH)
    valid_mask = (
        df["chem_is_valid"].fillna(False).astype(bool)
        if "chem_is_valid" in df.columns
        else pd.Series(True, index=df.index)
    )
    valid = df.loc[valid_mask].copy()
    target_col = detect_target(valid, args.target)

    desc_cols = [c for c in DESCRIPTOR_FEATURES if c in valid.columns]
    X_desc = valid[desc_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0) if desc_cols else None
    X_morgan = build_morgan_matrix(valid)

    report: dict[str, Any] = {
        "valid_rows": int(len(valid)),
        "descriptor_features": desc_cols,
        "morgan_available": X_morgan is not None,
        "target_column": target_col,
        "candidates": {},
    }

    OUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    if target_col is None:
        report["status"] = "no_target_column"
        OUT_REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("No target column found; wrote candidate report ->", OUT_REPORT)
        return


    if target_col and target_col in desc_cols:
        print(f"WARNING: target '{target_col}' is inside descriptor features; dropping from X_desc to avoid leakage.")
        desc_cols = [c for c in desc_cols if c != target_col]
        X_desc = valid[desc_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0) if desc_cols else None

    labeled = valid.dropna(subset=[target_col]).copy()
    if len(labeled) < 4:
        report["status"] = "insufficient_labeled_rows"
        OUT_REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"Only {len(labeled)} labeled rows; skipped CV.")
        return

    idx = labeled.index
    y = labeled[target_col]
    is_reg = pd.api.types.is_numeric_dtype(y) and y.nunique(dropna=True) > 2

    from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor
    from sklearn.model_selection import KFold, StratifiedKFold, cross_val_score
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    n_splits = min(5, len(labeled))
    if is_reg:
        cv = KFold(n_splits=n_splits, shuffle=True, random_state=42)
        y_vec = y.astype(float)
        scoring = "r2"
        est_factory = lambda: GradientBoostingRegressor(random_state=42)
    else:
        y_vec = y.astype(str)
        min_cls = int(y_vec.value_counts().min())
        if min_cls < 2 or n_splits < 2:
            report["status"] = "insufficient_class_counts"
            OUT_REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
            return
        cv = StratifiedKFold(n_splits=min(n_splits, min_cls), shuffle=True, random_state=42)
        scoring = "accuracy"
        est_factory = lambda: GradientBoostingClassifier(random_state=42)

    best_score = -np.inf
    best_bundle: dict[str, Any] | None = None

    if X_desc is not None:
        Xd = X_desc.loc[idx]
        pipe = make_pipeline(StandardScaler(), est_factory())
        scores = cross_val_score(pipe, Xd, y_vec, cv=cv, scoring=scoring)
        mean_s = float(np.mean(scores))
        report["candidates"]["gb_descriptors"] = {
            "scoring": scoring,
            "cv_mean": round(mean_s, 4),
            "cv_std": round(float(np.std(scores)), 4),
        }
        if mean_s > best_score:
            pipe.fit(Xd, y_vec)
            best_score = mean_s
            best_bundle = {"name": "gb_descriptors", "pipeline": pipe, "features": desc_cols, "mode": "descriptors"}

    if X_morgan is not None:
        pos = [valid.index.get_loc(i) for i in idx]
        Xm = X_morgan[pos]
        est = est_factory()
        scores = cross_val_score(est, Xm, y_vec, cv=cv, scoring=scoring)
        mean_s = float(np.mean(scores))
        report["candidates"]["gb_morgan_256"] = {
            "scoring": scoring,
            "cv_mean": round(mean_s, 4),
            "cv_std": round(float(np.std(scores)), 4),
        }
        if mean_s > best_score:
            est.fit(Xm, y_vec)
            best_score = mean_s
            best_bundle = {"name": "gb_morgan_256", "pipeline": est, "mode": "morgan_256"}

    if best_bundle is not None:
        OUT_BEST.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(best_bundle, OUT_BEST)
        report["best_candidate"] = best_bundle["name"]
        report["best_artifact"] = str(OUT_BEST)

    OUT_REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("Wrote candidate comparison ->", OUT_REPORT)


if __name__ == "__main__":
    main()
