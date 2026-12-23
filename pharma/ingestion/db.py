from __future__ import annotations

from pathlib import Path
import sqlite3
from typing import Any

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS compounds (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    compound_id TEXT NOT NULL,
    name TEXT,
    raw_smiles TEXT NOT NULL,
    canonical_smiles TEXT,
    inchikey TEXT,
    formula TEXT,
    mol_wt REAL,
    clogp REAL,
    tpsa REAL,
    hbd INTEGER,
    hba INTEGER,
    rotatable_bonds INTEGER,
    is_valid INTEGER NOT NULL,
    validation_error TEXT,
    source TEXT NOT NULL,
    source_uri TEXT NOT NULL,
    retrieved_at TEXT NOT NULL,
    UNIQUE(compound_id, source, canonical_smiles)
);
"""


def init_db(db_path: str | Path) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute(SCHEMA_SQL)
    conn.commit()
    return conn


def upsert_compound_record(conn: sqlite3.Connection, record: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO compounds (
            compound_id, name, raw_smiles, canonical_smiles, inchikey,
            formula, mol_wt, clogp, tpsa, hbd, hba, rotatable_bonds,
            is_valid, validation_error, source, source_uri, retrieved_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            record["compound_id"],
            record.get("name", ""),
            record["raw_smiles"],
            record.get("canonical_smiles"),
            record.get("inchikey"),
            record.get("formula"),
            record.get("mol_wt"),
            record.get("clogp"),
            record.get("tpsa"),
            record.get("hbd"),
            record.get("hba"),
            record.get("rotatable_bonds"),
            1 if record.get("is_valid") else 0,
            record.get("error"),
            record["source"],
            record["source_uri"],
            record["retrieved_at"],
        ),
    )
    conn.commit()
