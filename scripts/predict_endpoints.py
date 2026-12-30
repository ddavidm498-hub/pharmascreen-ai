from __future__ import annotations

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

MODEL_MAP = {
    "baseline": Path("models/baseline_pipeline.joblib"),
    "candidate": Path("models/candidate_gb_pipeline.joblib"),
}
DESC_CSV = Path("data/processed/endpoint_dataset_descriptors.csv")
OUT_CSV = Path("data/processed/endpoint_dataset_predictions.csv")


def _extract_estimator_and_features(bundle: object):
    if isinstance(bundle, dict):
        pipe = bundle.get("pipeline") or bundle.get("model") or bundle
        feats = bundle.get("features")
        mode = bundle.get("mode", "descriptors")
        name = bundle.get("name", "candidate")
    else:
        pipe, feats, mode, name = bundle, None, "descriptors", "model"
    return pipe, feats, mode, name


def main() -> None:
    parser = argparse.ArgumentParser(description="Score batch descriptors with baseline or candidate model.")
    parser.add_argument("--model", choices=["auto", "baseline", "candidate"], default="auto")
    parser.add_argument("--input", type=Path, default=DESC_CSV)
    parser.add_argument("--output", type=Path, default=OUT_CSV)
    parser.add_argument("--compare", action="store_true", help="Score with both baseline and candidate when available")
    args = parser.parse_args()

    if args.model == "auto":
        cmp_path = Path("artifacts/model_comparison.json")
        chosen = MODEL_MAP["baseline"]
        if cmp_path.exists():
            import json
            cmp_data = json.loads(cmp_path.read_text(encoding="utf-8-sig"))
            best_art = cmp_data.get("best_artifact")
            if best_art and Path(best_art).exists():
                chosen = Path(best_art)
        model_path = chosen
    else:
        model_path = MODEL_MAP[args.model]
    if not model_path.exists():
        raise FileNotFoundError(f"Model artifact not found: {model_path}")
    if not args.input.exists():
        raise FileNotFoundError(f"Descriptors CSV not found: {args.input}")

    df = pd.read_csv(args.input)
    bundle = joblib.load(model_path)
    pipe, feats, mode, name = _extract_estimator_and_features(bundle)

    if mode == "morgan_256":
        from scripts.train_candidate_models import build_morgan_matrix
        X = build_morgan_matrix(df, n_bits=256, radius=2)
        if X is None:
            raise RuntimeError("RDKit Morgan fingerprints unavailable for morgan_256 model.")
    else:
        feature_cols = list(feats) if feats else [
            c for c in ("chem_mw", "chem_clogp", "chem_tpsa", "chem_hbd", "chem_hba", "chem_qed", "chem_morgan_bits_on")
            if c in df.columns
        ]
        X = df[feature_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0)

    preds = pipe.predict(X)
    out_df = df.copy()
    col_name = f"pred_{args.model}"
    out_df[col_name] = preds
    if args.model == "baseline" and "pred_baseline" not in out_df.columns:
        out_df["pred_baseline"] = preds

    args.output.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(args.output, index=False)

    card_path = Path(f"docs/model_card_{args.model}.json")
    card_path.parent.mkdir(parents=True, exist_ok=True)
    card_path.write_text(
        json.dumps(
            {
                "model_arg": args.model,
                "model_name": name,
                "mode": mode,
                "artifact": str(model_path),
                "rows_scored": int(len(out_df)),
                "prediction_column": col_name,
                "pred_min": float(np.min(preds)) if len(preds) else None,
                "pred_max": float(np.max(preds)) if len(preds) else None,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    if args.compare and MODEL_MAP["candidate"].exists():
        cand_bundle = joblib.load(MODEL_MAP["candidate"])
        c_pipe, c_feats, c_mode, _ = _extract_estimator_and_features(cand_bundle)
        if c_mode == "morgan_256":
            from scripts.train_candidate_models import build_morgan_matrix
            Xc = build_morgan_matrix(df, n_bits=256, radius=2)
        else:
            c_cols = list(c_feats) if c_feats else [
                c for c in ("chem_mw", "chem_clogp", "chem_tpsa", "chem_hbd", "chem_hba", "chem_qed", "chem_morgan_bits_on")
                if c in df.columns
            ]
            Xc = df[c_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0)
        if Xc is not None:
            out_df["pred_candidate"] = c_pipe.predict(Xc)
            if "pred_baseline" in out_df.columns:
                out_df["pred_delta"] = out_df["pred_candidate"] - out_df["pred_baseline"]
            out_df.to_csv(args.output, index=False)
    print(f"Scored {len(out_df)} rows using {args.model} -> {args.output} (card: {card_path})")


if __name__ == "__main__":
    main()
