from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = REPO_ROOT / "data/raw/endpoint_dataset.csv"


def _fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "pharmascreen-ai/0.4"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_slice(cids: list[int], chembl_limit: int = 15) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    if cids:
        cid_str = ",".join(str(c) for c in cids)
        url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{cid_str}/property/CanonicalSMILES,Title/JSON"
        data = _fetch_json(url)
        for item in data.get("PropertyTable", {}).get("Properties", []):
            smiles = item.get("CanonicalSMILES") or item.get("ConnectivitySMILES")
            if smiles:
                rows.append(
                    {
                        "compound_id": f"PUBCHEM_{item['CID']}",
                        "name": item.get("Title", ""),
                        "smiles": smiles,
                        "source": "pubchem",
                    }
                )
    if chembl_limit > 0:
        q = urllib.parse.urlencode({"molecule_structures__canonical_smiles__isnull": "false", "limit": chembl_limit})
        url = f"https://www.ebi.ac.uk/chembl/api/data/molecule.json?{q}"
        data = _fetch_json(url)
        for mol in data.get("molecules", []):
            structs = mol.get("molecule_structures") or {}
            smiles = structs.get("canonical_smiles")
            if smiles:
                rows.append(
                    {
                        "compound_id": mol.get("molecule_chembl_id", ""),
                        "name": mol.get("pref_name") or mol.get("molecule_chembl_id", ""),
                        "smiles": smiles,
                        "source": "chembl",
                    }
                )
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch PubChem/ChEMBL rows, enrich, and score batch predictions.")
    parser.add_argument("--cids", default="2244,3672,5090,2519,4091", help="Comma-separated PubChem CIDs")
    parser.add_argument("--chembl-limit", type=int, default=15)
    args = parser.parse_args()

    cids = [int(x.strip()) for x in args.cids.split(",") if x.strip()]
    fetched = fetch_slice(cids, args.chembl_limit)

    RAW_CSV.parent.mkdir(parents=True, exist_ok=True)
    existing = pd.read_csv(RAW_CSV) if RAW_CSV.exists() else pd.DataFrame()
    combined = pd.concat([existing, fetched], ignore_index=True) if not existing.empty else fetched
    dedup_col = "smiles" if "smiles" in combined.columns else "compound_id"
    if dedup_col in combined.columns:
        combined = combined.drop_duplicates(subset=[dedup_col], keep="first")
    combined.to_csv(RAW_CSV, index=False)

    env = dict(**__import__("os").environ, PYTHONPATH=str(REPO_ROOT))
    for script in ("scripts/enrich_endpoints.py", "scripts/predict_endpoints.py"):
        subprocess.run([sys.executable, str(REPO_ROOT / script)], env=env, check=True)
    print(f"Updated {RAW_CSV} ({len(combined)} rows) and refreshed batch predictions.")


if __name__ == "__main__":
    main()
