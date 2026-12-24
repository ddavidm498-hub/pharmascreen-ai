from __future__ import annotations

from pathlib import Path
import pickle
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pharma.prediction.baseline import predict_with_ad
from pharma.ranking.scorer import score_candidate
from pharma.reporting.report import write_prioritisation_report


def main() -> None:
    db_path = ROOT / "data" / "processed" / "pharmascreen.sqlite"
    model_path = ROOT / "models" / "baseline_rf.pkl"

    artifacts = None
    if model_path.exists():
        with model_path.open("rb") as f:
            artifacts = pickle.load(f)

    rows = []
    if db_path.exists():
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        compounds = [dict(r) for r in conn.execute("SELECT * FROM compounds").fetchall()]
        conn.close()

        for c in compounds:
            pred = None
            smi = c.get("canonical_smiles") or c.get("raw_smiles")
            if artifacts is not None and smi:
                pred = predict_with_ad(artifacts, smi)
            rows.append(score_candidate(c, pred))

    rows.sort(key=lambda x: x["composite_prioritisation_index"], reverse=True)
    paths = write_prioritisation_report(rows, ROOT / "reports", run_meta={"db": str(db_path)})
    print("Wrote:", {k: str(v) for k, v in paths.items()})


if __name__ == "__main__":
    main()

def partition_records_for_report(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """Split compound rows into valid ranked candidates and excluded/invalid SMILES."""
    valid_rows: list[dict] = []
    invalid_rows: list[dict] = []
    for row in rows:
        is_valid = row.get("is_valid", 1)
        has_smiles = bool((row.get("canonical_smiles") or row.get("raw_smiles") or "").strip())
        if int(is_valid or 0) == 1 and has_smiles:
            valid_rows.append(row)
        else:
            invalid_rows.append(row)
    return valid_rows, invalid_rows


def render_excluded_smiles_section(invalid_rows: list[dict]) -> str:
    """Render an explicit Markdown section for excluded or invalid SMILES records."""
    lines = ["## Excluded / Invalid SMILES", ""]
    if not invalid_rows:
        lines.append("_None — all evaluated records passed SMILES validation._")
        return "\n".join(lines)

    lines.extend([
        "| compound_id | name | raw_smiles | validation_error | source |",
        "| --- | --- | --- | --- | --- |",
    ])
    for row in invalid_rows:
        cid = str(row.get("compound_id") or "")
        name = str(row.get("name") or "")
        raw_smiles = str(row.get("raw_smiles") or "")
        err = str(row.get("validation_error") or "Invalid or unparseable SMILES")
        src = str(row.get("source") or "")
        lines.append(f"| {cid} | {name} | `{raw_smiles}` | {err} | {src} |")
    return "\n".join(lines)
