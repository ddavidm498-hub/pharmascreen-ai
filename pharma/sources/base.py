from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class SourceRecord:
    compound_id: str = ""
    source: str
    external_id: str
    name: str = ""
    canonical_smiles: str | None = None
    raw_smiles: str | None = None
    inchi_key: str | None = None
    is_valid: int = 1
    validation_error: str | None = None
    retrieved_at: str = field(default_factory=utc_now_iso)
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
            "retrieved_at": self.retrieved_at,
            "metadata": dict(self.metadata),
        }
