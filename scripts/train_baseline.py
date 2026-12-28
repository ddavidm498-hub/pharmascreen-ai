from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

DATA_PATH = Path("data/processed/endpoint_dataset_descriptors.csv")
CARD_PATH = Path("docs/model_card_baseline.json")


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Missing {DATA_PATH}. Run scripts/enrich_endpoints.py first.")

    df = pd.read_csv(DATA_PATH)
    valid_df = df[df["chem_is_valid"].fillna(False).astype(bool)].copy()

    feature_cols = [
        c for c in ("chem_mw", "chem_clogp", "chem_tpsa", "chem_hbd", "chem_hba", "chem_qed", "chem_morgan_bits_on")
        if c in valid_df.columns
    ]

    print(f"Valid rows available: {len(valid_df)} / {len(df)}")
    print(f"Descriptor features: {feature_cols}")
    if feature_cols:
        print(valid_df[feature_cols].describe().round(3).to_string())

    if CARD_PATH.exists():
        card = json.loads(CARD_PATH.read_text(encoding="utf-8-sig"))
        print("Baseline card keys:", list(card.keys()))


if __name__ == "__main__":
    main()
