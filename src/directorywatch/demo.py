"""Deterministic SYNTHETIC data for the demo console.

Every provider, NPI, address and plan below is generated. Nothing here is a
real person, a real plan, or a measured result. The real inputs (Plan-Net
crawls, NPPES, Medicare enrollment, billing) plug in through the crawler and
the Spark pipeline.
"""
from __future__ import annotations

import random

from .npi import npi_check_digit

FIRST = ["Maya", "Arjun", "Elena", "James", "Priya", "Omar", "Grace", "Luis", "Hannah", "Wei",
         "Fatima", "Noah", "Sofia", "Daniel", "Aisha", "Ethan", "Leah", "Ravi", "Chloe", "Marcus"]
LAST = ["Patel", "Nguyen", "Okafor", "Schmidt", "Garcia", "Kim", "Johnson", "Haddad", "Rossi",
        "Chen", "Walker", "Iyer", "Lopez", "Brennan", "Sato", "Mensah", "Novak", "Reyes"]
# (NUCC code, NUCC description, free-text variants seen in directories)
SPECIALTIES = [
    ("207Q00000X", "Family Medicine", ["Family Medicine", "family practice", "FM / Primary Care"]),
    ("207R00000X", "Internal Medicine", ["Internal Medicine", "internist", "Int. Med"]),
    ("2084P0800X", "Psychiatry", ["Psychiatry", "psychiatrist - adult", "Behavioral Health (MD)"]),
    ("207RC0000X", "Cardiovascular Disease", ["Cardiology", "cardio", "Heart & Vascular"]),
    ("208000000X", "Pediatrics", ["Pediatrics", "peds", "Child Health"]),
    ("207X00000X", "Orthopaedic Surgery", ["Orthopedics", "ortho surgery", "Bone & Joint"]),
    ("103T00000X", "Psychologist", ["Psychologist", "therapy - psychology", "Counseling (PhD)"]),
]
STREETS = ["Main St", "Oak Avenue", "Maple Rd", "Park Blvd", "Cedar Drive", "Lake St", "Hill Road"]
CITIES = [("Columbus", "OH", "43215"), ("Dayton", "OH", "45402"), ("Toledo", "OH", "43604"),
          ("Akron", "OH", "44308"), ("Cleveland", "OH", "44113")]
PLANS = ["Demo MA Plan North", "Demo MA Plan South", "Demo Medicaid Plan East", "Demo Medicaid Plan West"]


def _npi(rng: random.Random) -> str:
    base = rng.choice("12") + "".join(rng.choice("0123456789") for _ in range(8))
    return base + str(npi_check_digit(base))


def _addr(rng: random.Random) -> tuple[str, str, str, str]:
    city, state, zip_ = rng.choice(CITIES)
    return f"{rng.randint(10, 9999)} {rng.choice(STREETS)}", city, state, zip_


def generate(seed: int = 7, n_providers: int = 140) -> tuple[list[dict], list[dict]]:
    rng = random.Random(seed)
    nppes = []
    for _ in range(n_providers):
        code, desc, variants = rng.choice(SPECIALTIES)
        line, city, state, zip_ = _addr(rng)
        nppes.append({
            "npi": _npi(rng), "name": f"{rng.choice(FIRST)} {rng.choice(LAST)}",
            "taxonomy_code": code, "taxonomy_desc": desc, "_variants": variants,
            "address": line, "city": city, "state": state, "zip": zip_,
            "status": "deactivated" if rng.random() < 0.07 else "active",
            "medicare_enrolled": rng.random() > 0.12,
            "months_since_last_claim": None if rng.random() < 0.08 else rng.choice([0, 0, 1, 1, 2, 3, 5, 14, 20]),
        })

    listings = []
    for plan in PLANS:
        for i, p in enumerate(rng.sample(nppes, 32)):
            line, city, zip_ = p["address"], p["city"], p["zip"]
            if rng.random() < 0.14:  # directory still shows an old practice address
                line, city, _, zip_ = _addr(rng)
            npi = p["npi"]
            r = rng.random()
            if r < 0.12:
                npi = None  # listing published without an NPI
            elif r < 0.17:  # transcription error -> check digit fails
                npi = npi[:9] + str((int(npi[9]) + rng.randint(1, 9)) % 10)
            title = rng.choice(["", "Dr. ", ""])
            listings.append({
                "listing_id": f"{plan[5:].replace(' ', '-').lower()}-{i:03d}", "plan": plan, "npi": npi,
                "name": f"{title}{p['name']}", "specialty_text": rng.choice(p["_variants"]),
                "address": line, "city": city, "state": "OH", "zip": zip_,
            })
        for j in range(3):  # listings with no NPPES counterpart at all
            line, city, state, zip_ = _addr(rng)
            code, desc, variants = rng.choice(SPECIALTIES)
            listings.append({
                "listing_id": f"{plan[5:].replace(' ', '-').lower()}-x{j}", "plan": plan,
                "npi": _npi(rng) if rng.random() < 0.5 else None,
                "name": f"{rng.choice(FIRST)} {rng.choice(LAST)}", "specialty_text": rng.choice(variants),
                "address": line, "city": city, "state": state, "zip": zip_,
            })
    for p in nppes:
        p.pop("_variants")
    return listings, nppes
