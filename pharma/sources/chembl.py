import json, urllib.parse, urllib.request
from .base import SourceRecord, utc_now_iso

BASE = "https://www.ebi.ac.uk/chembl/api/data"

def fetch_chembl_molecule(chembl_id: str, timeout: int = 20) -> SourceRecord:
cid = chembl_id.strip().upper()
uri = f"{BASE}/molecule/{urllib.parse.quote(cid)}.json"
req = urllib.request.Request(uri, headers={"Accept": "application/json", "User-Agent": "PharmaScreenAI/1.0"})
with urllib.request.urlopen(req, timeout=timeout) as resp:
    doc = json.loads(resp.read().decode("utf-8"))
structs = doc.get("molecule_structures") or {}
props = doc.get("molecule_properties") or {}
return SourceRecord(
    compound_id=cid,
    name=doc.get("pref_name") or cid,
    raw_smiles=structs.get("canonical_smiles"),
    inchikey=structs.get("standard_inchi_key"),
    source="chembl",
    source_uri=uri,
    retrieved_at=utc_now_iso(),
    extra={"max_phase": doc.get("max_phase"), "mw_freebase": props.get("mw_freebase"), "alogp": props.get("alogp"), "psa": props.get("psa")},
)
