from __future__ import annotations

import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

DEFAULT_INPUT = Path("data/processed/endpoint_dataset_descriptors.csv")
DEFAULT_MODEL = Path("models/baseline_pipeline.joblib")
DEFAULT_OUTPUT = Path("data/processed/endpoint_dataset_predictions.csv")

FALLBACK_FEATURES = [
    "chem_mw",
    "chem_clogp",
    "chem_tpsa",
    "chem_hbd",
    "chem_hba",
    "chem_qed",
    "chem_morgan_bits_on",
]


def run_batch_predictions(
    input_path: Path = DEFAULT_INPUT,
    model_path: Path = DEFAULT_MODEL,
    output_path: Path = DEFAULT_OUTPUT,
) -> pd.DataFrame:
    if not input_path.exists():
        raise FileNotFoundError(f"Missing {input_path}. Run scripts/enrich_endpoints.py first.")

    df = pd.read_csv(input_path).copy()
    valid_mask = (
        df["chem_is_valid"].fillna(False).astype(bool)
        if "chem_is_valid" in df.columns
        else pd.Series(True, index=df.index)
    )

    df["pred_baseline"] = np.nan
    df["pred_score_mode"] = "unscored_invalid"

    if valid_mask.any():
        if model_path.exists():
            bundle = joblib.load(model_path)
            pipeline = bundle["pipeline"] if isinstance(bundle, dict) and "pipeline" in bundle else bundle
            features = (
                bundle.get("features", FALLBACK_FEATURES)
                if isinstance(bundle, dict)
                else FALLBACK_FEATURES
            )
            available = [c for c in features if c in df.columns]
            X_valid = df.loc[valid_mask, available].apply(pd.to_numeric, errors="coerce").fillna(0.0)
            preds = pipeline.predict(X_valid)
            df.loc[valid_mask, "pred_baseline"] = preds
            df.loc[valid_mask, "pred_score_mode"] = "baseline_pipeline"

            if hasattr(pipeline, "predict_proba"):
                probs = pipeline.predict_proba(X_valid)
                if probs.ndim == 2 and probs.shape[1] >= 2:
                    df.loc[valid_mask, "pred_proba_pos"] = probs[:, 1]
        else:
            qed = (
                pd.to_numeric(df.loc[valid_mask, "chem_qed"], errors="coerce").fillna(0.0)
                if "chem_qed" in df.columns
                else 0.0
            )
            df.loc[valid_mask, "pred_baseline"] = qed
            df.loc[valid_mask, "pred_score_mode"] = "qed_fallback"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Score enriched endpoints with the persisted baseline pipeline.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    out_df = run_batch_predictions(args.input, args.model, args.output)
    print(f"Wrote {len(out_df)} rows -> {args.output}")


if __name__ == "__main__":
    main()
