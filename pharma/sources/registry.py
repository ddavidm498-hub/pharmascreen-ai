from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .base import SourceRecord


def cache_key(source: str, identifier: str) -> str:
    raw = f"{source.strip().lower()}::{identifier.strip()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


class SourceRegistry:
    def __init__(self, cache_dir: str | Path = "data/cache") -> None:
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def cache_key(self, source: str, identifier: str) -> str:
        return cache_key(source, identifier)

    def _path_for(self, key: str) -> Path:
        return self.cache_dir / f"{key}.json"

    def read_cache(self, key: str) -> list[dict[str, Any]] | None:
        path = self._path_for(key)
        if not path.exists():
            return None
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict) and isinstance(payload.get("records"), list):
            return list(payload["records"])
        if isinstance(payload, list):
            return list(payload)
        return None

    def write_cache(self, key: str, records: list[dict[str, Any] | SourceRecord]) -> Path:
        path = self._path_for(key)
        serialized = [
            rec.to_dict() if isinstance(rec, SourceRecord) else dict(rec)
            for rec in records
        ]
        payload = {
            "key": key,
            "cached_at": datetime.now(timezone.utc).isoformat(),
            "records": serialized,
        }
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return path


def read_cache(key: str, cache_dir: str | Path = "data/cache") -> list[dict[str, Any]] | None:
    return SourceRegistry(cache_dir=cache_dir).read_cache(key)


def write_cache(
    key: str,
    records: list[dict[str, Any] | SourceRecord],
    cache_dir: str | Path = "data/cache",
) -> Path:
    return SourceRegistry(cache_dir=cache_dir).write_cache(key, records)


def cache_records(
    records: list[SourceRecord | dict[str, Any]],
    cache_dir: str | Path = "data/cache",
    tag: str = "lookup",
) -> Path:
    registry = SourceRegistry(cache_dir=cache_dir)
    key = registry.cache_key("batch", f"{tag}:{len(records)}")
    return registry.write_cache(key, records)

