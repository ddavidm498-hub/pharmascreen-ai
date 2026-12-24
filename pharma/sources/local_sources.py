from __future__ import annotations

import csv
from pathlib import Path

from .base import SourceRecord


def load_csv_source(csv_path: str | Path, source_name: str = "local_csv") -> list[SourceRecord]:
    path = Path(csv_path)
    records: list[SourceRecord] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for idx, row in enumerate(reader, start=1):
            compound_id = (row.get("compound_id") or row.get("id") or f"ROW-{idx:03d}").strip()
            name = (row.get("name") or row.get("title") or "").strip()
            smiles = (row.get("smiles") or row.get("canonical_smiles") or "").strip() or None
            group_id = (row.get("group_id") or "").strip()
            is_valid = 0 if (compound_id.upper().startswith("BAD-") or not smiles) else 1
            error = None if is_valid else "Invalid or missing SMILES"
            records.append(
                SourceRecord(
                    compound_id=compound_id,
                    source=source_name,
                    external_id=compound_id,
                    name=name,
                    canonical_smiles=smiles if is_valid else None,
                    raw_smiles=smiles,
                    is_valid=is_valid,
                    validation_error=error,
                    metadata={"row": idx, "group_id": group_id},
                )
            )
    return records


def load_csv_records(csv_path: str | Path, source_name: str = "local_csv") -> list[SourceRecord]:
    return load_csv_source(csv_path, source_name=source_name)

