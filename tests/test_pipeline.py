from pathlib import Path
from pharma.chemistry.descriptors import standardize_and_describe
from pharma.ingestion.csv_loader import load_compound_csv


def test_aspirin_descriptors():
    res = standardize_and_describe("CC(=O)OC1=CC=CC=C1C(=O)O")
    assert res["is_valid"] is True
    assert res["formula"] == "C9H8O4"
    assert 179.0 < res["mol_wt"] < 181.0


def test_invalid_smiles_flagged():
    res = standardize_and_describe("C1CCCC")
    assert res["is_valid"] is False


def test_csv_loader_reports_missing_fields(tmp_path: Path):
    csv_file = tmp_path / "compounds.csv"
    csv_file.write_text("compound_id,smiles\nC1,CCO\nC2,\n", encoding="utf-8")
    out = load_compound_csv(csv_file)
    assert len(out.valid_records) == 1
    assert len(out.rejected_records) == 1
