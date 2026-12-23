from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any


def write_prioritisation_report(
    ranked_rows: list[dict[str, Any]],
    out_dir: str | Path,
    run_meta: dict[str, Any] | None = None,
) -> dict[str, Path]:
    dest = Path(out_dir)
    dest.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_metadata": run_meta or {},
        "candidates": ranked_rows,
    }
    json_path = dest / f"prioritisation_{ts}.json"
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    lines = [
        "# PharmaScreen AI — Candidate Prioritisation Report",
        "",
        f"- Generated (UTC): `{payload['generated_at_utc']}`",
        "- Notice: Research-only prioritisation; not clinical or regulatory evidence.",
        "",
        "| Compound ID | Name | Index | Flags |",
        "| --- | --- | --- | --- |",
    ]
    for r in ranked_rows:
        flags = ", ".join(r.get("flags", [])) or "none"
        lines.append(
            f"| {r.get('compound_id')} | {r.get('name')} | {r.get('composite_prioritisation_index')} | {flags} |"
        )

    md_path = dest / f"prioritisation_{ts}.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"json": json_path, "markdown": md_path}
