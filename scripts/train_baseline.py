from __future__ import annotations

import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pharma.prediction.baseline import (
    predict_with_ad,
    save_artifacts_and_card,
    train_group_split_baseline,
)


def load_endpoint_csv(csv_path: Path) -> list[dict]:
    records = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            smi = (row.get("smiles") or "").strip()
            lbl = (row.get("label") or "").strip()
            grp = (row.get("group") or smi).strip()
            if not smi or lbl not in {"0", "1"}:
                continue
            records.append({"smiles": smi, "label": int(lbl), "group": grp})
    return records


def main() -> None:
    dataset_path = ROOT / "data" / "raw" / "endpoint_dataset.csv"
    if dataset_path.exists():
        records = load_endpoint_csv(dataset_path)
        endpoint_name = "curated_csv_endpoint"
        print(f"Loaded {len(records)} rows from {dataset_path}")
    else:
        records = [
            {"smiles": "CC(=O)OC1=CC=CC=C1C(=O)O", "label": 1, "group": "salicylate"},
            {"smiles": "O=C(O)c1ccccc1O", "label": 1, "group": "salicylate"},
            {"smiles": "CC(=O)Nc1ccc(O)cc1", "label": 1, "group": "anilide"},
            {"smiles": "CC(C)Cc1ccc(C(C)C(=O)O)cc1", "label": 1, "group": "profens"},
            {"smiles": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C", "label": 0, "group": "xanthine"},
            {"smiles": "Cn1cnc2c1c(=O)n(C)c(=O)n2C", "label": 0, "group": "xanthine"},
            {"smiles": "CCO", "label": 0, "group": "alcohol"},
            {"smiles": "CCCCO", "label": 0, "group": "alcohol"},
            {"smiles": "c1ccccc1", "label": 0, "group": "aromatic"},
            {"smiles": "Cc1ccccc1", "label": 0, "group": "aromatic"},
        ]
        endpoint_name = "toy_demo_endpoint"
        print("No data/raw/endpoint_dataset.csv found; using toy fallback.")

    artifacts, metrics = train_group_split_baseline(records, endpoint_name=endpoint_name)
    save_artifacts_and_card(
        artifacts,
        metrics,
        model_path=ROOT / "models" / "baseline_rf.pkl",
        card_path=ROOT / "docs" / "model_card_baseline.json",
    )
    print("Metrics:", metrics)
    print("OOD check:", predict_with_ad(artifacts, "CC(C)CCCC(C)C1CCC2C1(C)CCC3C2CC=C4C3(C)CCC(O)C4"))


if __name__ == "__main__":
    main()
