from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import pandas as pd

REQUIRED_COLUMNS = {"compound_id", "smiles"}


@dataclass
class IngestionResult:
    valid_records: list[dict[str, Any]]
    rejected_records: list[dict[str, Any]]


def load_compound_csv(csv_path: str | Path, source_name: str = "uploaded_csv") -> IngestionResult:
    path = Path(csv_path)
    if not path.exists() or path.suffix.lower() != ".csv":
        raise ValueError(f"Expected an existing .csv file, got: {path}")

    df = pd.read_csv(path, dtype=str).fillna("")
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    retrieved_at = datetime.now(timezone.utc).isoformat()
    valid: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for idx, row in df.iterrows():
        cid = row.get("compound_id", "").strip()
        smiles = row.get("smiles", "").strip()
        row_source = row.get("source", "").strip() or source_name
        name = row.get("name", "").strip()

        if not cid or not smiles:
            rejected.append({
                "row_index": int(idx),
                "compound_id": cid or "<missing>",
                "reason": "Missing compound_id or smiles",
            })
            continue

        valid.append({
            "compound_id": cid,
            "name": name,
            "raw_smiles": smiles,
            "source": row_source,
            "source_uri": str(path.resolve()),
            "retrieved_at": retrieved_at,
        })

    return IngestionResult(valid_records=valid, rejected_records=rejected)
