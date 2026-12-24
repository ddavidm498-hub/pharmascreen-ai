from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any

from .base import SourceRecord

PUBCHEM_PROPS = (
    "Title,CanonicalSMILES,IsomericSMILES,InChIKey,"
    "MolecularFormula,MolecularWeight,XLogP,TPSA"
)


def _get_json(url: str, timeout: float = 15.0) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "PharmaScreenAI/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_pubchem_by_cid(cid: str | int, compound_id: str | None = None) -> SourceRecord:
    cid_str = str(cid).strip()
    url = (
        f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/"
        f"{cid_str}/property/{PUBCHEM_PROPS}/JSON"
    )
    data = _get_json(url)
    props = data["PropertyTable"]["Properties"][0]
    smiles = props.get("CanonicalSMILES") or props.get("IsomericSMILES")
    return SourceRecord(
        compound_id=compound_id or f"PUBCHEM-{cid_str}",
        source="pubchem",
        external_id=cid_str,
        name=props.get("Title", ""),
        canonical_smiles=smiles,
        raw_smiles=props.get("IsomericSMILES") or smiles,
        inchi_key=props.get("InChIKey"),
        is_valid=1 if smiles else 0,
        validation_error=None if smiles else "Missing SMILES from PubChem",
        metadata=props,
    )


def fetch_pubchem_by_name(name: str, compound_id: str | None = None) -> SourceRecord:
    encoded = urllib.parse.quote(name.strip())
    cids_data = _get_json(
        f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{encoded}/cids/JSON"
    )
    cids = cids_data["IdentifierList"]["CID"]
    return fetch_pubchem_by_cid(cids[0], compound_id=compound_id)

