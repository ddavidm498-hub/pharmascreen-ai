from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import pandas as pd


EXTERNAL_CACHE_PATH = Path("data/external/external_catalogue.csv")
ENDPOINT_DATASET_PATH = Path("data/raw/endpoint_dataset.csv")


def normalize_source_record(
    record: dict[str, Any],
    *,
    source: str,
    query_value: str,
    endpoint_label: str | None = None,
) -> dict[str, Any]:
    """Normalize a PubChem or ChEMBL payload into a flat catalogue row."""
    fetched_at = datetime.now(timezone.utc).isoformat()
    compound_id = (
        record.get("molecule_chembl_id")
        or record.get("cid")
        or record.get("CID")
        or query_value
    )
    smiles = (
        record.get("canonical_smiles")
        or record.get("smiles")
        or record.get("ConnectivitySMILES")
        or record.get("CanonicalSMILES")
        or ""
    )
    inchikey = (
        record.get("standard_inchi_key")
        or record.get("inchikey")
        or record.get("InChIKey")
        or ""
    )
    mw = (
        record.get("molecular_weight")
        or record.get("mw")
        or record.get("MolecularWeight")
        or ""
    )
    name = (
        record.get("pref_name")
        or record.get("title")
        or record.get("Title")
        or str(compound_id)
    )

    return {
        "source": source.lower(),
        "source_id": str(compound_id),
        "query": str(query_value),
        "name": str(name),
        "smiles": str(smiles),
        "inchikey": str(inchikey),
        "molecular_weight": str(mw),
        "endpoint_label": "" if endpoint_label is None else str(endpoint_label),
        "fetched_at_utc": fetched_at,
    }


def save_to_external_catalogue(
    rows: list[dict[str, Any]],
    cache_path: Path = EXTERNAL_CACHE_PATH,
) -> pd.DataFrame:
    """Append and deduplicate fetched records in data/external/external_catalogue.csv."""
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    incoming = pd.DataFrame(rows)

    if cache_path.exists():
        existing = pd.read_csv(cache_path, dtype=str).fillna("")
        combined = pd.concat([existing, incoming], ignore_index=True)
    else:
        combined = incoming

    combined = combined.drop_duplicates(subset=["source", "source_id"], keep="last")
    combined.to_csv(cache_path, index=False)
    return combined


def append_to_endpoint_dataset(
    rows: list[dict[str, Any]],
    dataset_path: Path = ENDPOINT_DATASET_PATH,
) -> pd.DataFrame:
    """Merge normalized records into data/raw/endpoint_dataset.csv safely."""
    dataset_path.parent.mkdir(parents=True, exist_ok=True)
    incoming = pd.DataFrame(rows)

    if dataset_path.exists():
        base_df = pd.read_csv(dataset_path)
        for col in base_df.columns:
            if col not in incoming.columns:
                incoming[col] = ""
        aligned = incoming[base_df.columns]
        merged = pd.concat([base_df, aligned], ignore_index=True)
        dedup_cols = [c for c in ["smiles", "inchikey"] if c in merged.columns]
        if dedup_cols:
            merged = merged.drop_duplicates(subset=dedup_cols, keep="first")
    else:
        merged = incoming

    merged.to_csv(dataset_path, index=False)
    return merged

def validate_staging_frames(
    external_path: Path = EXTERNAL_CACHE_PATH,
    endpoint_path: Path = ENDPOINT_DATASET_PATH,
) -> dict[str, dict[str, int | bool]]:
    """Verify staged CSVs exist, parse cleanly, and contain non-empty SMILES."""
    report: dict[str, dict[str, int | bool]] = {}
    for name, path in (("external", external_path), ("endpoint", endpoint_path)):
        if not path.exists():
            report[name] = {"exists": False, "rows": 0, "cols": 0, "non_empty_smiles": 0}
            continue
        df = pd.read_csv(path, dtype=str).fillna("")
        smiles_col = next((c for c in ("smiles", "canonical_smiles", "SMILES") if c in df.columns), None)
        non_empty = int((df[smiles_col].str.strip() != "").sum()) if smiles_col else 0
        report[name] = {
            "exists": True,
            "rows": int(len(df)),
            "cols": int(len(df.columns)),
            "non_empty_smiles": non_empty,
        }
    return report
