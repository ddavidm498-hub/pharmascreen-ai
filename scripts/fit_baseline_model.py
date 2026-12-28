from __future__ import annotations

import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd

DATA_PATH = Path("data/processed/endpoint_dataset_descriptors.csv")
OUT_METRICS = Path("artifacts/baseline_metrics.json")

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
    if explicit and explicit in df.columns:
        return explicit
    for col in ("label", "target", "active", "activity", "endpoint", "y", "pic50", "pIC50"):
        if col in df.columns:
            return col
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description="Fit a baseline model on valid enriched endpoints.")
    parser.add_argument("--target", default=None, help="Optional target column name")
    args = parser.parse_args()

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Missing {DATA_PATH}. Run scripts/enrich_endpoints.py first.")

    df = pd.read_csv(DATA_PATH)
    valid = df[df["chem_is_valid"].fillna(False).astype(bool)].copy()
    features = [c for c in CANDIDATE_FEATURES if c in valid.columns]
    X = valid[features].apply(pd.to_numeric, errors="coerce").fillna(0.0)

    target_col = detect_target_column(valid, args.target)
    OUT_METRICS.parent.mkdir(parents=True, exist_ok=True)

    summary: dict[str, object] = {
        "valid_rows": int(len(valid)),
        "total_rows": int(len(df)),
        "features": features,
        "target_column": target_col,
    }

    if target_col is None or len(valid) < 4:
        summary["status"] = "feature_summary_only"
        summary["feature_means"] = {k: round(float(v), 4) for k, v in X.mean().items()}
        OUT_METRICS.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("No labeled target column (or <4 valid rows); saved descriptor summary ->", OUT_METRICS)
        print(json.dumps(summary, indent=2))
        return

    y = valid[target_col]
    is_numeric_regression = pd.api.types.is_numeric_dtype(y) and y.nunique(dropna=True) > 2

    from sklearn.model_selection import KFold, StratifiedKFold, cross_val_score
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    n_splits = min(5, len(valid))
    if is_numeric_regression:
        from sklearn.ensemble import RandomForestRegressor
        model = make_pipeline(StandardScaler(), RandomForestRegressor(n_estimators=100, random_state=42))
        cv = KFold(n_splits=n_splits, shuffle=True, random_state=42)
        scores = cross_val_score(model, X, y.astype(float), cv=cv, scoring="r2")
        summary["task"] = "regression"
        summary["cv_r2_mean"] = round(float(np.mean(scores)), 4)
        summary["cv_r2_std"] = round(float(np.std(scores)), 4)
    else:
        from sklearn.ensemble import RandomForestClassifier
        y_cls = y.astype(str)
        min_cls = int(y_cls.value_counts().min())
        if min_cls >= 2 and n_splits >= 2:
            cv = StratifiedKFold(n_splits=min(n_splits, min_cls), shuffle=True, random_state=42)
            model = make_pipeline(StandardScaler(), RandomForestClassifier(n_estimators=100, random_state=42))
            scores = cross_val_score(model, X, y_cls, cv=cv, scoring="accuracy")
            summary["task"] = "classification"
            summary["cv_accuracy_mean"] = round(float(np.mean(scores)), 4)
            summary["cv_accuracy_std"] = round(float(np.std(scores)), 4)
        else:
            summary["status"] = "insufficient_class_counts"

    OUT_METRICS.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("Saved baseline metrics ->", OUT_METRICS)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
