# DirectoryWatch — Ghost-Network Detector

Medicare Advantage and Medicaid plans must publish their provider networks as public
FHIR APIs (CMS Interoperability rule, Da Vinci **PDex Plan-Net** profile). Many listed
providers are "ghosts": retired, moved, deactivated, or never taking the plan.
DirectoryWatch crawls those directories, checks every listing against **CMS NPPES**,
Medicare enrollment and billing activity, scores each listing for ghost risk, and puts the
riskiest in front of a data steward whose decisions become training labels.

![Steward console](docs/screenshot.png)

> **Status: v0.1, early scaffold.** The console runs on **synthetic demo data**:
> every provider, NPI and plan shown is generated (`src/directorywatch/demo.py`) and none of
> the numbers are findings. See the roadmap for what is real today.

## Architecture

```
Plan-Net FHIR APIs ──► crawler (httpx) ──┐
                                          ├─► validate NPI (Luhn) ─► match name+address ─► features ─► ghost-risk score
NPPES monthly/weekly ─► PySpark on EMR ──┘        │                                                      │
   (SCD Type 2 history in PostgreSQL)              │                                                      ▼
Medicare enrollment, billing ──────────────────────┘                          FastAPI ─► Next.js steward console
                                                                                 ▲              │ accept / reject
                                                                                 └── labels ◄───┘
Orchestration: Airflow (dags/directorywatch_dag.py)
```

## What works now

| Piece | Where | State |
|---|---|---|
| NPI check-digit validation (Luhn with the `80840` prefix) | `src/directorywatch/npi.py` | done, tested |
| Plan-Net FHIR crawler (PractitionerRole + includes, pagination, flattening) | `src/directorywatch/crawler/plannet.py` | parsing tested on a fixture bundle; not yet run against a live plan endpoint |
| Name + address matching for listings with no usable NPI (ZIP blocking) | `src/directorywatch/matching.py` | done, tested |
| Enrichment + risk features | `src/directorywatch/pipeline/enrich.py` | done |
| Ghost-risk score with reason codes | `src/directorywatch/scoring.py` | **hand-weighted baseline**, not a trained model |
| FastAPI: review queue, plan scorecards, decisions → labels (SQLite) | `api/main.py` | done, tested |
| Next.js + TypeScript console (MUI X DataGrid, Highcharts) | `frontend/` | done |
| PySpark NPPES → SCD2 job, Postgres schema | `src/directorywatch/pipeline/nppes_scd2.py`, `sql/schema.sql` | written, not yet run |
| Airflow DAG | `dags/directorywatch_dag.py` | skeleton |

## Roadmap

- [ ] Crawl live Plan-Net endpoints from the CMS-listed payer directories
- [ ] Run the SCD2 load on real NPPES full + weekly files on EMR
- [ ] XGBoost ghost-risk model on 2017–2023 NPPES snapshots (labels: later deactivation / practice move), out-of-time validation, SHAP reason codes
- [ ] Hand-verified audit sample to measure precision of flags
- [ ] Specialty free text → NUCC taxonomy benchmark: fuzzy baseline vs self-hosted Qwen (vLLM) vs Claude; accuracy, latency, cost per 1K listings, traced in Langfuse
- [ ] Feed steward labels back into retraining
- [ ] Deploy on AWS

## Run it

Backend (Python 3.11+):

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows;  source .venv/bin/activate on macOS/Linux
pip install -e ".[dev]"
pytest
uvicorn api.main:app --port 8000
```

Frontend (Node 20+):

```bash
cd frontend
npm install
npm run dev                   # http://localhost:3000
```

## API

| Method | Path | |
|---|---|---|
| GET | `/health` | liveness |
| GET | `/api/summary` | KPI counts |
| GET | `/api/listings?flagged_only=true` | review queue, highest risk first |
| GET | `/api/plans/scorecard` | per-plan signal counts and flag rate |
| POST | `/api/listings/{id}/decision` | `{"decision": "accept" \| "reject"}` |
| GET | `/api/labels` | steward decisions as training labels |
