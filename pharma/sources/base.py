from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SourceRecord:
    compound_id: str = ""
    source: str = ""
    external_id: str = ""
    name: str = ""
    canonical_smiles: str | None = None
    raw_smiles: str | None = None
    inchi_key: str | None = None
    is_valid: int = 1
    validation_error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "compound_id": self.compound_id,
            "source": self.source,
            "external_id": self.external_id,
            "name": self.name,
            "canonical_smiles": self.canonical_smiles,
            "raw_smiles": self.raw_smiles,
            "inchi_key": self.inchi_key,
            "is_valid": self.is_valid,
            "validation_error": self.validation_error,
            "metadata": dict(self.metadata),
        }

def utc_now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()
