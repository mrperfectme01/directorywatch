"""Match directory listings that lack a usable NPI to NPPES records on name + address."""
from __future__ import annotations

import re
from difflib import SequenceMatcher

_ABBREV = {
    "street": "st", "avenue": "ave", "road": "rd", "boulevard": "blvd", "drive": "dr",
    "suite": "ste", "north": "n", "south": "s", "east": "e", "west": "w",
}
_TITLES = {"dr", "md", "do", "np", "pa", "dds", "phd", "mr", "mrs", "ms"}


def norm_name(name: str) -> str:
    toks = re.sub(r"[^a-z ]", " ", name.lower()).split()
    return " ".join(sorted(t for t in toks if t not in _TITLES))


def norm_addr(addr: str) -> str:
    toks = re.sub(r"[^a-z0-9 ]", " ", addr.lower()).split()
    return " ".join(_ABBREV.get(t, t) for t in toks)


def _sim(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


def match_listing(listing: dict, candidates: list[dict], threshold: float = 0.85) -> tuple[dict | None, float]:
    """Best NPPES candidate for a listing, blocked on 5-digit ZIP.

    Score = 0.6 * name similarity + 0.4 * address similarity.
    Returns (record, score) or (None, best_score) when below threshold.
    """
    zip5 = str(listing.get("zip", ""))[:5]
    lname, laddr = norm_name(listing["name"]), norm_addr(listing["address"])
    best, best_score = None, 0.0
    for c in candidates:
        if str(c.get("zip", ""))[:5] != zip5:
            continue
        s = 0.6 * _sim(lname, norm_name(c["name"])) + 0.4 * _sim(laddr, norm_addr(c["address"]))
        if s > best_score:
            best, best_score = c, s
    return (best, best_score) if best_score >= threshold else (None, best_score)
