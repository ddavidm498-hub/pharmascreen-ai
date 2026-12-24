import csv
from pathlib import Path
from .base import SourceRecord, utc_now_iso

def load_csv_source(csv_path: str | Path, source_name: str = "local_csv") -> list[SourceRecord]:
path = Path(csv_path)
records: list[SourceRecord] = []
with path.open("r", encoding="utf-8", newline="") as fh:
    for idx, row in enumerate(csv.DictReader(fh), start=1):
        smiles = (row.get("smiles") or row.get("raw_smiles") or "").strip() or None
        records.append(
            SourceRecord(
                compound_id=(row.get("compound_id") or f"{source_name.upper()}-{idx:03d}").strip(),
                name=(row.get("name") or row.get("compound_id") or f"Row {idx}").strip(),
                raw_smiles=smiles,
                inchikey=(row.get("inchikey") or "").strip() or None,
                source=row.get("source") or source_name,
                source_uri=str(path.resolve()),
                retrieved_at=utc_now_iso(),
                extra={k: v for k, v in row.items() if k not in {"smiles", "raw_smiles", "inchikey", "source"}},
            )
        )
return records
