# PharmaScreen AI (Research Prototype)

Modular Python research platform for compound ingestion, RDKit standardisation/descriptors, UniProt/RCSB PDB target lookup, baseline ML with applicability-domain checks, transparent multi-criteria ranking, and report export.

## Setup (Windows / 64-bit Python 3.11)
- Create venv: `py -3.11-64 -m venv .venv`
- Activate: `.\.venv\Scripts\Activate.ps1`
- Install deps: `pip install -r requirements.txt`

## Run
- `pytest -v`
- `python scripts\ingest_demo.py`
- `python scripts\fetch_demo_entities.py`
- `python scripts\train_baseline.py`
- `python scripts\rank_and_export.py`
- `streamlit run app\main.py`

## Disclaimer
Educational and research-support prototype only. Outputs are hypothesis-generating and must not be used for clinical decisions or medication changes.
## Phases 2?4 & Batch Scoring

```powershell
$env:PYTHONPATH = "."
.\.venv\Scripts\python.exe .\scripts\predict_endpoints.py
.\.venv\Scripts\pytest.exe -q
```
