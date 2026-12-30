from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any

from .base import SourceRecord

CHEMBL_BASE = "https://www.ebi.ac.uk/chembl/api/data"


def _get_json(url: str, timeout: float = 15.0) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "PharmaScreenAI/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_chembl_molecule(chembl_id: str, compound_id: str | None = None) -> SourceRecord:
    cid = chembl_id.strip().upper()
    url = f"{CHEMBL_BASE}/molecule/{urllib.parse.quote(cid)}.json"
    data = _get_json(url)
    structs = data.get("molecule_structures") or {}
    smiles = structs.get("canonical_smiles")
    inchi_key = structs.get("standard_inchi_key")
    pref_name = data.get("pref_name") or ""
    return SourceRecord(
        compound_id=compound_id or f"CHEMBL-{cid}",
        source="chembl",
        external_id=cid,
        name=pref_name,
        canonical_smiles=smiles,
        raw_smiles=smiles,
        inchi_key=inchi_key,
        is_valid=1 if smiles else 0,
        validation_error=None if smiles else "Missing canonical_smiles from ChEMBL",
        metadata=data,
    )


def search_chembl_by_name(query: str, limit: int = 5) -> list[dict[str, Any]]:
    encoded = urllib.parse.quote(query.strip())
    url = f"{CHEMBL_BASE}/molecule/search.json?q={encoded}&limit={int(limit)}"
    payload = _get_json(url)
    return list(payload.get("molecules") or [])

def fetch_chembl_by_id(chembl_id: str) -> dict[str, object]:
    """Fetch a single ChEMBL molecule record from /molecule/{id}.json."""
    norm_id = (chembl_id or "").strip().upper()
    if not norm_id:
        raise ValueError("ChEMBL Molecule ID is required.")
    if not norm_id.startswith("CHEMBL"):
        norm_id = f"CHEMBL{norm_id}"
    url = f"{CHEMBL_BASE}/molecule/{norm_id}.json"
    payload = _get_json(url)
    if not isinstance(payload, dict):
        return {}
    if "molecule_chembl_id" in payload:
        return payload
    mol = payload.get("molecule")
    return dict(mol) if isinstance(mol, dict) else dict(payload)
