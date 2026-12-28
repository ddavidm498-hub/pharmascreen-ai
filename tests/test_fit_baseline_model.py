from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_detect_target_column_validation() -> None:
    sys.path.insert(0, str(REPO_ROOT))
    from scripts.fit_baseline_model import detect_target_column

    df = pd.DataFrame({"chem_mw": [180.0, 220.0], "pic50": [6.1, 7.4]})
    assert detect_target_column(df, None) == "pic50"
    assert detect_target_column(df, "pic50") == "pic50"

    with pytest.raises(ValueError, match="not found"):
        detect_target_column(df, "nonexistent_target")


def test_fit_baseline_model_cli_invalid_target_exits_nonzero(tmp_path: Path) -> None:
    proc_dir = tmp_path / "data" / "processed"
    proc_dir.mkdir(parents=True)
    csv_path = proc_dir / "endpoint_dataset_descriptors.csv"
    pd.DataFrame(
        {
            "chem_is_valid": [True, True, True, True],
            "chem_mw": [180.0, 200.0, 220.0, 240.0],
            "chem_clogp": [1.2, 2.1, 2.8, 3.0],
            "chem_tpsa": [40.0, 55.0, 60.0, 70.0],
            "chem_hbd": [1, 1, 2, 1],
            "chem_hba": [3, 4, 4, 5],
            "chem_qed": [0.7, 0.8, 0.6, 0.75],
            "chem_morgan_bits_on": [20, 24, 28, 30],
        }
    ).to_csv(csv_path, index=False)

    script_copy = tmp_path / "fit_baseline_model.py"
    script_copy.write_text(
        (REPO_ROOT / "scripts" / "fit_baseline_model.py")
        .read_text(encoding="utf-8-sig")
        .replace(
            'DATA_PATH = Path("data/processed/endpoint_dataset_descriptors.csv")',
            f'DATA_PATH = Path(r"{csv_path}")',
        )
        .replace(
            'OUT_METRICS = Path("artifacts/baseline_metrics.json")',
            f'OUT_METRICS = Path(r"{tmp_path / "artifacts" / "baseline_metrics.json"}")',
        ),
        encoding="utf-8",
    )

    res = subprocess.run(
        [sys.executable, str(script_copy), "--target", "missing_col"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode != 0
    assert "missing_col" in res.stderr or "missing_col" in res.stdout


def test_model_card_baseline_readable_with_utf8_sig() -> None:
    card_path = REPO_ROOT / "docs" / "model_card_baseline.json"
    if not card_path.exists():
        pytest.skip("docs/model_card_baseline.json not present")
    payload = json.loads(card_path.read_text(encoding="utf-8-sig"))
    assert isinstance(payload, dict)
