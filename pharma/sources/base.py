from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any

@dataclass
class SourceRecord:
compound_id: str
name: str
raw_smiles: str | None
inchikey: str | None
source: str
source_uri: str
retrieved_at: str
extra: dict[str, Any]

def to_dict(self) -> dict[str, Any]:
    return asdict(self)

def utc_now_iso() -> str:
return datetime.now(timezone.utc).isoformat()
