from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pharma.chemistry.descriptors import standardize_and_describe
from pharma.ingestion.csv_loader import load_compound_csv
from pharma.ingestion.db import init_db, upsert_compound_record


def main() -> None:
    csv_path = ROOT / "data" / "raw" / "sample_compounds.csv"
    db_path = ROOT / "data" / "processed" / "pharmascreen.sqlite"

    result = load_compound_csv(csv_path, source_name="demo_csv")
    conn = init_db(db_path)

    inserted = 0
    for rec in result.valid_records:
        desc = standardize_and_describe(rec["raw_smiles"])
        merged = {**rec, **desc}
        upsert_compound_record(conn, merged)
        inserted += 1

    conn.close()
    print(f"Processed valid rows: {inserted}")
    print(f"Rejected CSV rows: {len(result.rejected_records)}")
    for rej in result.rejected_records:
        print("  REJECTED:", rej)


if __name__ == "__main__":
    main()
