from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

RAW_CSV = Path("data/raw/endpoint_dataset.csv")


def main() -> None:
    parser = argparse.ArgumentParser(description="Merge external assay labels into raw endpoint dataset.")
    parser.add_argument("--labels", type=Path, required=True, help="CSV with compound_id or smiles + target column")
    parser.add_argument("--target-col", required=True, help="Target column name in --labels")
    parser.add_argument("--key", choices=["compound_id", "smiles"], default="compound_id")
    args = parser.parse_args()

    if not RAW_CSV.exists():
        raise FileNotFoundError(f"Missing {RAW_CSV}")
    labels_df = pd.read_csv(args.labels)
    if args.key not in labels_df.columns or args.target_col not in labels_df.columns:
        raise ValueError(f"Expected '{args.key}' and '{args.target_col}' in {args.labels}")

    raw_df = pd.read_csv(RAW_CSV)
    sub = labels_df[[args.key, args.target_col]].drop_duplicates(subset=[args.key], keep="last")
    merged = raw_df.merge(sub, on=args.key, how="left")
    merged.to_csv(RAW_CSV, index=False)
    print(f"Merged {args.target_col} on {args.key} into {RAW_CSV} ({merged[args.target_col].notna().sum()} labeled rows).")


if __name__ == "__main__":
    main()
