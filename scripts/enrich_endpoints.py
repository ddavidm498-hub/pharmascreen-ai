from __future__ import annotations

import argparse
from pathlib import Path
import pandas as pd

from pharma.chemistry.descriptors import standardize_and_describe


def enrich_csv(input_path: Path, output_path: Path, smiles_col: str = "smiles") -> None:
    df = pd.read_csv(input_path)
    if smiles_col not in df.columns:
        raise ValueError(f"Column '{smiles_col}' not found in {input_path}. Columns: {list(df.columns)}")

    records = [standardize_and_describe(str(s) if pd.notna(s) else "") for s in df[smiles_col]]
    enriched = pd.DataFrame(records)

    merged = pd.concat([df.reset_index(drop=True), enriched.add_prefix("chem_")], axis=1)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(output_path, index=False)

    valid_count = int(enriched["is_valid"].sum()) if "is_valid" in enriched else 0
    print(f"Wrote {len(merged)} rows ({valid_count} valid SMILES) -> {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Enrich endpoint dataset with Phase 2 descriptors.")
    parser.add_argument("--input", default="data/raw/endpoint_dataset.csv")
    parser.add_argument("--output", default="data/processed/endpoint_dataset_descriptors.csv")
    parser.add_argument("--smiles-col", default="smiles")
    args = parser.parse_args()
    enrich_csv(Path(args.input), Path(args.output), args.smiles_col)


if __name__ == "__main__":
    main()
