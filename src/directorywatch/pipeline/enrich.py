"""Join directory listings to NPPES / Medicare / billing data and build risk features."""
from __future__ import annotations

from ..matching import match_listing, norm_addr
from ..npi import is_valid_npi


def enrich(listings: list[dict], nppes: list[dict]) -> list[dict]:
    by_npi = {r["npi"]: r for r in nppes}
    out = []
    for l in listings:
        npi_valid = is_valid_npi(l.get("npi"))
        rec, match_method, match_score = None, None, None
        if npi_valid and l["npi"] in by_npi:
            rec, match_method = by_npi[l["npi"]], "npi"
        else:
            rec, score = match_listing(l, nppes)
            match_score = round(score, 3)
            if rec:
                match_method = "name_address"
        feats = {
            "npi_present": bool(l.get("npi")),
            "npi_valid": npi_valid,
            "nppes_found": rec is not None,
            "match_method": match_method,
            "match_score": match_score,
            "deactivated": bool(rec and rec["status"] == "deactivated"),
            "address_mismatch": bool(rec and norm_addr(rec["address"]) != norm_addr(l["address"])),
            "medicare_enrolled": bool(rec and rec["medicare_enrolled"]),
            "months_since_last_claim": rec["months_since_last_claim"] if rec else None,
            "nppes_npi": rec["npi"] if rec else None,
            "nppes_address": f'{rec["address"]}, {rec["city"]} {rec["zip"]}' if rec else None,
        }
        out.append({**l, **feats})
    return out
