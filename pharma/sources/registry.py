import hashlib, json
from pathlib import Path
from .base import SourceRecord

def cache_records(records: list[SourceRecord], cache_dir: str | Path = "data/cache", tag: str = "batch") -> Path:
out_dir = Path(cache_dir)
out_dir.mkdir(parents=True, exist_ok=True)
digest = hashlib.sha256(tag.encode("utf-8")).hexdigest()[:10]
out_path = out_dir / f"sources_{tag}_{digest}.json"
out_path.write_text(json.dumps([r.to_dict() for r in records], indent=2), encoding="utf-8")
return out_path
