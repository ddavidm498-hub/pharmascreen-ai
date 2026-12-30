from __future__ import annotations

import importlib
import json
from pathlib import Path

import joblib
import pandas as pd
import pytest
from sklearn.dummy import DummyRegressor


def test_phase4_scripts_exist() -> None:
    scripts_dir = Path("scripts")
    assert scripts_dir.exists()
    present = {p.name for p in scripts_dir.glob("*.py")}
    assert "predict_endpoints.py" in present


def test_train_candidate_models_if_present(tmp_path: Path, monkeypatch) -> None:
    if not Path("scripts/train_candidate_models.py").exists():
        pytest.skip("scripts/train_candidate_models.py not present")

    tcm = importlib.import_module("scripts.train_candidate_models")
    csv_path = tmp_path / "endpoint_dataset_descriptors.csv"
    pd.DataFrame(
        {
            "chem_is_valid": [True, True, True, True],
            "chem_canonical_smiles": [
                "CC(=O)Oc1ccccc1C(=O)O",
                "CCO",
                "c1ccccc1",
                "CN1C=NC2=C1C(=O)N(C)C(=O)N2C",
            ],
            "chem_mw": [180.16, 46.07, 78.11, 194.19],
            "chem_clogp": [1.31, -0.03, 1.69, -0.07],
            "chem_tpsa": [63.6, 20.23, 0.0, 58.44],
            "chem_hbd": [1, 1, 0, 0],
            "chem_hba": [3, 1, 0, 6],
            "chem_qed": [0.55, 0.41, 0.44, 0.73],
            "chem_morgan_bits_on": [24, 6, 8, 28],
        }
    ).to_csv(csv_path, index=False)

    out_report = tmp_path / "model_comparison.json"
    out_best = tmp_path / "candidate_gb_pipeline.joblib"
    monkeypatch.setattr(tcm, "DATA_PATH", csv_path)
    monkeypatch.setattr(tcm, "OUT_REPORT", out_report)
    monkeypatch.setattr(tcm, "OUT_BEST", out_best)
    monkeypatch.setattr("sys.argv", ["train_candidate_models.py"])

    tcm.main()
    payload = json.loads(out_report.read_text(encoding="utf-8"))
    assert payload["valid_rows"] == 4


def test_fetch_and_score_if_present(monkeypatch) -> None:
    if not Path("scripts/fetch_and_score.py").exists():
        pytest.skip("scripts/fetch_and_score.py not present")

    fas = importlib.import_module("scripts.fetch_and_score")

    def fake_fetch(url: str) -> dict:
        if "pubchem" in url:
            return {
                "PropertyTable": {
                    "Properties": [
                        {
                            "CID": 2244,
                            "Title": "Aspirin",
                            "CanonicalSMILES": "CC(=O)Oc1ccccc1C(=O)O",
                        }
                    ]
                }
            }
        return {
            "molecules": [
                {
                    "molecule_chembl_id": "CHEMBL25",
                    "pref_name": "ASPIRIN",
                    "molecule_structures": {"canonical_smiles": "CC(=O)Oc1ccccc1C(=O)O"},
                }
            ]
        }

    monkeypatch.setattr(fas, "_fetch_json", fake_fetch)
    df = fas.fetch_slice([2244], chembl_limit=1)
    assert set(df["source"]) == {"pubchem", "chembl"}
    assert len(df) == 2


def test_predict_endpoints_compare_writes_delta(tmp_path: Path, monkeypatch) -> None:
    pred_mod = importlib.import_module("scripts.predict_endpoints")

    desc_csv = tmp_path / "endpoint_dataset_descriptors.csv"
    pd.DataFrame(
        {
            "chem_mw": [180.16, 194.19],
            "chem_clogp": [1.31, -0.07],
            "chem_tpsa": [63.6, 58.44],
            "chem_hbd": [1, 0],
            "chem_hba": [3, 6],
            "chem_qed": [0.55, 0.73],
            "chem_morgan_bits_on": [24, 28],
        }
    ).to_csv(desc_csv, index=False)

    base_model = tmp_path / "baseline_pipeline.joblib"
    cand_model = tmp_path / "candidate_gb_pipeline.joblib"

    m_base = DummyRegressor(strategy="constant", constant=1.0).fit([[0]] * 2, [1.0, 1.0])
    m_cand = DummyRegressor(strategy="constant", constant=2.5).fit([[0]] * 2, [2.5, 2.5])

    joblib.dump({"name": "dummy_base", "mode": "descriptors", "pipeline": m_base}, base_model)
    joblib.dump({"name": "dummy_cand", "mode": "descriptors", "pipeline": m_cand}, cand_model)

    out_csv = tmp_path / "endpoint_dataset_predictions.csv"
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    (tmp_path / 'artifacts').mkdir(exist_ok=True)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(pred_mod, "MODEL_MAP", {"baseline": base_model, "candidate": cand_model})
    monkeypatch.setattr(pred_mod, "DESC_CSV", desc_csv)
    monkeypatch.setattr(pred_mod, "OUT_CSV", out_csv)
    monkeypatch.setattr(
        "sys.argv",
        [
            "predict_endpoints.py",
            "--model",
            "baseline",
            "--compare",
            "--input",
            str(desc_csv),
            "--output",
            str(out_csv),
        ],
    )

    pred_mod.main()
    import numpy as np
    scored = pd.read_csv(out_csv)
    assert {"pred_baseline", "pred_candidate", "pred_delta"}.issubset(scored.columns)
    assert np.allclose(scored["pred_delta"].to_numpy(dtype=float), 1.5, atol=1e-6)

def test_attach_assay_labels_merges_on_compound_id(tmp_path: Path, monkeypatch) -> None:
    import importlib
    aal = importlib.import_module("scripts.attach_assay_labels")

    raw_csv = tmp_path / "endpoint_dataset.csv"
    labels_csv = tmp_path / "labels.csv"
    pd.DataFrame({"compound_id": ["CHEMBL25", "CHEMBL99"], "smiles": ["CCO", "c1ccccc1"]}).to_csv(raw_csv, index=False)
    pd.DataFrame({"compound_id": ["CHEMBL25"], "assay_pic50": [7.4]}).to_csv(labels_csv, index=False)

    monkeypatch.setattr(aal, "RAW_CSV", raw_csv)
    monkeypatch.setattr("sys.argv", ["attach_assay_labels.py", "--labels", str(labels_csv), "--target-col", "assay_pic50", "--key", "compound_id"])

    aal.main()
    merged = pd.read_csv(raw_csv)
    assert merged.loc[merged["compound_id"] == "CHEMBL25", "assay_pic50"].iloc[0] == 7.4
    assert pd.isna(merged.loc[merged["compound_id"] == "CHEMBL99", "assay_pic50"].iloc[0])
