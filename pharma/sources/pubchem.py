import json, time, urllib.parse, urllib.request
from .base import SourceRecord, utc_now_iso

BASE = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"

def fetch_pubchem_by_cid(cid: int, timeout: int = 20) -> SourceRecord:
    props = "Title,CanonicalSMILES,IsomericSMILES,InChIKey,MolecularFormula,MolecularWeight,XLogP,TPSA"
uri = f"{BASE}/compound/cid/{cid}/property/{props}/JSON"
req = urllib.request.Request(uri, headers={"User-Agent": "PharmaScreenAI/1.0"})
with urllib.request.urlopen(req, timeout=timeout) as resp:
    payload = json.loads(resp.read().decode("utf-8"))
row = payload["PropertyTable"]["Properties"][0]
smiles = row.get("IsomericSMILES") or row.get("CanonicalSMILES")
time.sleep(0.22)
return SourceRecord(
    compound_id=f"CID-{cid}",
    name=row.get("Title") or f"CID-{cid}",
    raw_smiles=smiles,
    inchikey=row.get("InChIKey"),
    source="pubchem",
    source_uri=uri,
    retrieved_at=utc_now_iso(),
    extra={"cid": cid, "formula": row.get("MolecularFormula"), "mw": row.get("MolecularWeight"), "xlogp": row.get("XLogP"), "tpsa": row.get("TPSA")},
)

def fetch_pubchem_by_name(name: str, timeout: int = 20) -> SourceRecord:
    encoded = urllib.parse.quote(name.strip())
    uri = f"{BASE}/compound/name/{encoded}/cids/JSON"
    req = urllib.request.Request(uri, headers={"User-Agent": "PharmaScreenAI/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        cids = json.loads(resp.read().decode("utf-8"))["IdentifierList"]["CID"]
        return fetch_pubchem_by_cid(int(cids[0]), timeout=timeout)
