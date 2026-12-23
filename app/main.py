from pathlib import Path
import sqlite3
import pandas as pd
import streamlit as st

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "processed" / "pharmascreen.sqlite"

st.set_page_config(page_title="PharmaScreen AI", layout="wide")
st.title("PharmaScreen AI — Compound Catalogue & Profiles")
st.caption("Research-only prototype. Calculated descriptors are not clinical or efficacy claims.")

if not DB_PATH.exists():
    st.warning("Database not found. Run python scripts/ingest_demo.py first.")
    st.stop()

conn = sqlite3.connect(DB_PATH)
df = pd.read_sql_query("SELECT * FROM compounds ORDER BY id DESC", conn)
conn.close()

query = st.text_input("Search by compound_id, name, or InChIKey").strip().lower()
if query:
    mask = (
        df["compound_id"].fillna("").str.lower().str.contains(query)
        | df["name"].fillna("").str.lower().str.contains(query)
        | df["inchikey"].fillna("").str.lower().str.contains(query)
    )
    filtered = df[mask]
else:
    filtered = df

st.dataframe(
    filtered[["compound_id", "name", "is_valid", "canonical_smiles", "mol_wt", "clogp", "tpsa", "source"]],
    use_container_width=True,
)

if not filtered.empty:
    selected_id = st.selectbox("Inspect compound profile", filtered["compound_id"].unique())
    row = filtered[filtered["compound_id"] == selected_id].iloc[0]
    st.subheader(f"Profile: {row['compound_id']} ({row['name'] or 'Unnamed'})")
    st.json(row.to_dict())

