from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

DATA_PATH = Path("data/processed/endpoint_dataset_descriptors.csv")
OUT_METRICS = Path("artifacts/baseline_metrics.json")
OUT_MODEL = Path("models/baseline_pipeline.joblib")

CANDIDATE_FEATURES = [
    "chem_mw",
    "chem_clogp",
    "chem_tpsa",
    "chem_hbd",
    "chem_hba",
    "chem_qed",
    "chem_morgan_bits_on",
]


def detect_target_column(df: pd.DataFrame, explicit: str | None) -> str | None:
    if explicit:
        if explicit in df.columns:
            return explicit
        raise ValueError(f"Target column '{explicit}' not found. Available columns: {list(df.columns)}")
    for col in ("label", "target", "active", "activity", "endpoint", "y", "pic50", "pIC50"):
        if col in df.columns:
            return col
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Fit and persist a baseline model on valid enriched endpoints.")
    parser.add_argument("--target", default=None, help="Target column name in endpoint_dataset_descriptors.csv")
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

    features = [c for c in CANDIDATE_FEATURES if c in valid.columns]
    if not features:
        raise ValueError("No descriptor feature columns found in endpoint_dataset_descriptors.csv.")

    target_col = detect_target_column(valid, args.target)
    OUT_METRICS.parent.mkdir(parents=True, exist_ok=True)
    OUT_MODEL.parent.mkdir(parents=True, exist_ok=True)

    summary: dict[str, Any] = {
        "valid_rows": int(len(valid)),
        "total_rows": int(len(df)),
        "features": features,
        "target_column": target_col,
        "model_artifact": None,
    }

    if target_col is None:
        X = valid[features].apply(pd.to_numeric, errors="coerce").fillna(0.0)
        summary["status"] = "feature_summary_only"
        summary["feature_means"] = {str(k): round(float(v), 4) for k, v in X.mean().items()}
        OUT_METRICS.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("No target column detected; saved descriptor summary ->", OUT_METRICS)
        return

    labeled = valid.dropna(subset=[target_col]).copy()
    summary["labeled_rows"] = int(len(labeled))

    if len(labeled) < 4:
        summary["status"] = "insufficient_labeled_rows"
        OUT_METRICS.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"Only {len(labeled)} labeled rows for '{target_col}'; skipped CV.")
        return

    X = labeled[features].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    y = labeled[target_col]
    n_splits = min(5, len(labeled))

    if pd.api.types.is_numeric_dtype(y) and y.nunique(dropna=True) > 2:
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.model_selection import KFold, cross_val_score
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler

        model = make_pipeline(StandardScaler(), RandomForestRegressor(n_estimators=100, random_state=42))
        cv = KFold(n_splits=n_splits, shuffle=True, random_state=42)
        scores = cross_val_score(model, X, y.astype(float), cv=cv, scoring="r2")
        model.fit(X, y.astype(float))
        joblib.dump({"pipeline": model, "features": features, "task": "regression", "target": target_col}, OUT_MODEL)
        summary["task"] = "regression"
        summary["cv_r2_mean"] = round(float(np.mean(scores)), 4)
        summary["cv_r2_std"] = round(float(np.std(scores)), 4)
        summary["model_artifact"] = str(OUT_MODEL)
    else:
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.model_selection import StratifiedKFold, cross_val_score
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler

        y_cls = y.astype(str)
        min_cls = int(y_cls.value_counts().min())
        if min_cls >= 2 and n_splits >= 2:
            cv = StratifiedKFold(n_splits=min(n_splits, min_cls), shuffle=True, random_state=42)
            model = make_pipeline(StandardScaler(), RandomForestClassifier(n_estimators=100, random_state=42))
            scores = cross_val_score(model, X, y_cls, cv=cv, scoring="accuracy")
            model.fit(X, y_cls)
            joblib.dump({"pipeline": model, "features": features, "task": "classification", "target": target_col}, OUT_MODEL)
            summary["task"] = "classification"
            summary["cv_accuracy_mean"] = round(float(np.mean(scores)), 4)
            summary["cv_accuracy_std"] = round(float(np.std(scores)), 4)
            summary["model_artifact"] = str(OUT_MODEL)
        else:
            summary["status"] = "insufficient_class_counts"

    OUT_METRICS.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Saved baseline metrics and model -> {OUT_METRICS}, {OUT_MODEL}")


if __name__ == "__main__":
    main()
