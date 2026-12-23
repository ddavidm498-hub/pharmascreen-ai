from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pharma.prediction.baseline import predict_with_ad, save_artifacts_and_card, train_group_split_baseline


def main() -> None:
    demo_records = [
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
    artifacts, metrics = train_group_split_baseline(demo_records, endpoint_name="toy_demo_endpoint")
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
