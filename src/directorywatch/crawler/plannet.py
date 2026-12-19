"""Crawl a Da Vinci PDex Plan-Net (FHIR R4) provider directory.

Fetches PractitionerRole resources with their Practitioner and Location
included, follows `next` links, and flattens each role into one listing row.
"""
from __future__ import annotations

from typing import Iterator

import httpx

NPI_SYSTEM = "http://hl7.org/fhir/sid/us-npi"


def _npi(practitioner: dict) -> str | None:
    for ident in practitioner.get("identifier", []):
        if ident.get("system") == NPI_SYSTEM:
            return ident.get("value")
    return None


def _name(practitioner: dict) -> str:
    names = practitioner.get("name") or [{}]
    n = names[0]
    if n.get("text"):
        return n["text"]
    return " ".join([*n.get("given", []), n.get("family", "")]).strip()


def _address(location: dict) -> tuple[str, str, str, str]:
    a = location.get("address", {})
    return (" ".join(a.get("line", [])), a.get("city", ""), a.get("state", ""), a.get("postalCode", ""))


def flatten_bundle(bundle: dict, plan: str) -> list[dict]:
    """Turn one searchset Bundle into listing rows."""
    by_ref: dict[str, dict] = {}
    roles = []
    for entry in bundle.get("entry", []):
        res = entry.get("resource", {})
        rtype = res.get("resourceType")
        if rtype == "PractitionerRole":
            roles.append(res)
        elif rtype in ("Practitioner", "Location"):
            by_ref[f"{rtype}/{res.get('id')}"] = res

    rows = []
    for role in roles:
        prac = by_ref.get(role.get("practitioner", {}).get("reference", ""), {})
        specialty = ""
        if role.get("specialty"):
            sp = role["specialty"][0]
            specialty = sp.get("text") or (sp.get("coding") or [{}])[0].get("display", "")
        locs = role.get("location") or [{}]
        for loc_ref in locs:
            line, city, state, zip_ = _address(by_ref.get(loc_ref.get("reference", ""), {}))
            rows.append({
                "listing_id": f"{plan}:{role.get('id')}:{loc_ref.get('reference', '')}",
                "plan": plan,
                "npi": _npi(prac),
                "name": _name(prac),
                "specialty_text": specialty,
                "address": line, "city": city, "state": state, "zip": zip_,
            })
    return rows


def crawl(base_url: str, plan: str, page_size: int = 100, max_pages: int | None = None,
          client: httpx.Client | None = None) -> Iterator[dict]:
    """Yield listing rows from a Plan-Net endpoint, page by page."""
    own = client is None
    client = client or httpx.Client(timeout=30, headers={"Accept": "application/fhir+json"})
    url: str | None = f"{base_url.rstrip('/')}/PractitionerRole"
    params: dict | None = {
        "_count": page_size,
        "_include": ["PractitionerRole:practitioner", "PractitionerRole:location"],
    }
    pages = 0
    try:
        while url and (max_pages is None or pages < max_pages):
            resp = client.get(url, params=params)
            resp.raise_for_status()
            bundle = resp.json()
            yield from flatten_bundle(bundle, plan)
            pages += 1
            url = next((l["url"] for l in bundle.get("link", []) if l.get("relation") == "next"), None)
            params = None  # next links already carry the query
    finally:
        if own:
            client.close()
