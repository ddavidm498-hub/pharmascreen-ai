from pathlib import Path
import pytest

from pharma.sources.base import SourceRecord
from pharma.sources.local_sources import load_csv_records
from pharma.sources.registry import SourceRegistry


def test_source_record_validation_and_dict():
    rec = SourceRecord(
        source="pubchem",
        external_id="2244",
        name="Aspirin",
        canonical_smiles="CC(=O)OC1=CC=CC=C1C(=O)O",
        inchi_key="BSYNRYMUTXBXSQ-UHFFFAOYSA-N",
        is_valid=1,
    )
    payload = rec.to_dict()
    assert payload["source"] == "pubchem"
    assert payload["external_id"] == "2244"
    assert payload["is_valid"] == 1


def test_local_csv_ingestion_and_cache_hashing(tmp_path: Path):
    csv_path = tmp_path / "compounds.csv"
    csv_path.write_text(
        "compound_id,name,smiles,group_id\n"
        "CMP-001,Ibuprofen,CC(C)Cc1ccc(C(C)C(=O)O)cc1,grp_a\n"
        "BAD-999,BrokenSmiles,C1(=O,grp_b\n",
        encoding="utf-8",
    )

    records = load_csv_records(csv_path)
    assert len(records) == 2

    cache_dir = tmp_path / "cache"
    registry = SourceRegistry(cache_dir=cache_dir)
    key_one = registry.cache_key("local_csv", str(csv_path))
    key_two = registry.cache_key("local_csv", str(csv_path))
    assert key_one == key_two

    registry.write_cache(key_one, [r.to_dict() for r in records])
    cached = registry.read_cache(key_one)
    assert cached is not None
    assert len(cached) == 2
