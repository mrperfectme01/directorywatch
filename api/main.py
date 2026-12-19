"""FastAPI service: risk-scored review queue, plan scorecards, steward decisions."""
from __future__ import annotations

import os
import sqlite3
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from directorywatch import demo
from directorywatch.pipeline.enrich import enrich
from directorywatch.scoring import score

DB_PATH = Path(os.environ.get("DW_LABELS_DB", Path(__file__).resolve().parents[1] / "data" / "labels.db"))
FLAG_THRESHOLD = 0.5

app = FastAPI(title="DirectoryWatch API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_methods=["*"], allow_headers=["*"])


def _build() -> dict[str, dict]:
    listings, nppes = demo.generate()
    rows = {}
    for r in enrich(listings, nppes):
        r["risk"], r["reasons"] = score(r)
        r["flagged"] = r["risk"] >= FLAG_THRESHOLD
        rows[r["listing_id"]] = r
    return rows


LISTINGS = _build()


def _db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS steward_labels (
        listing_id TEXT PRIMARY KEY, decision TEXT NOT NULL, note TEXT,
        risk_at_review REAL, decided_at TEXT NOT NULL)""")
    return con


def _decisions() -> dict[str, str]:
    with _db() as con:
        return dict(con.execute("SELECT listing_id, decision FROM steward_labels"))


class Decision(BaseModel):
    decision: Literal["accept", "reject"]  # accept = confirmed ghost, reject = false positive
    note: str | None = None


@app.get("/health")
def health():
    return {"status": "ok", "listings": len(LISTINGS), "data": "synthetic-demo"}


@app.get("/api/summary")
def summary():
    rows = LISTINGS.values()
    dec = _decisions()
    return {
        "data_source": "synthetic-demo",
        "scorer": "heuristic-baseline-v0",
        "listings": len(LISTINGS),
        "plans": len({r["plan"] for r in rows}),
        "flagged": sum(r["flagged"] for r in rows),
        "npi_check_digit_fail": sum(r["npi_present"] and not r["npi_valid"] for r in rows),
        "matched_by_name_address": sum(r["match_method"] == "name_address" for r in rows),
        "reviewed": len(dec),
        "confirmed_ghost": sum(v == "accept" for v in dec.values()),
    }


@app.get("/api/listings")
def listings(flagged_only: bool = True):
    dec = _decisions()
    out = [{**r, "decision": dec.get(r["listing_id"])} for r in LISTINGS.values() if r["flagged"] or not flagged_only]
    return sorted(out, key=lambda r: -r["risk"])


@app.get("/api/plans/scorecard")
def scorecard():
    agg = defaultdict(lambda: defaultdict(int))
    for r in LISTINGS.values():
        a = agg[r["plan"]]
        a["listings"] += 1
        a["flagged"] += r["flagged"]
        for code in r["reasons"]:
            a[code] += 1
    return [{"plan": p, **v, "flag_rate": round(v["flagged"] / v["listings"], 3)} for p, v in sorted(agg.items())]


@app.post("/api/listings/{listing_id}/decision")
def decide(listing_id: str, body: Decision):
    if listing_id not in LISTINGS:
        raise HTTPException(404, "unknown listing")
    with _db() as con:
        con.execute("INSERT OR REPLACE INTO steward_labels VALUES (?, ?, ?, ?, ?)",
                    (listing_id, body.decision, body.note, LISTINGS[listing_id]["risk"],
                     datetime.now(timezone.utc).isoformat()))
    return {"listing_id": listing_id, "decision": body.decision}


@app.get("/api/labels")
def labels():
    """Steward decisions, exported as training labels for the next model run."""
    with _db() as con:
        cur = con.execute("SELECT * FROM steward_labels ORDER BY decided_at")
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, row)) for row in cur]
