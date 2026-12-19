"""Ghost-risk scoring.

v0.1 uses a hand-weighted logistic baseline so the review queue has an
ordering. It is NOT the trained model: the XGBoost model on 2017-2023 NPPES
snapshots (out-of-time validation, SHAP reason codes) replaces it later.
"""
from __future__ import annotations

import math

# (feature test, weight, reason code shown to stewards)
_RULES = [
    (lambda f: not f["nppes_found"], 2.6, "NOT_IN_NPPES"),
    (lambda f: f["deactivated"], 3.0, "NPI_DEACTIVATED"),
    (lambda f: f["npi_present"] and not f["npi_valid"], 1.4, "NPI_CHECK_DIGIT_FAIL"),
    (lambda f: f["address_mismatch"], 1.5, "ADDRESS_MOVED"),
    (lambda f: f["nppes_found"] and not f["medicare_enrolled"], 0.9, "NOT_MEDICARE_ENROLLED"),
    (lambda f: f["months_since_last_claim"] is None and f["nppes_found"], 1.2, "NO_BILLING_ACTIVITY"),
    (lambda f: (f["months_since_last_claim"] or 0) >= 12, 1.1, "NO_CLAIMS_12M"),
]
_BIAS = -2.4


def score(features: dict) -> tuple[float, list[str]]:
    z, reasons = _BIAS, []
    for test, w, code in _RULES:
        if test(features):
            z += w
            reasons.append((w, code))
    reasons.sort(reverse=True)
    return round(1 / (1 + math.exp(-z)), 3), [c for _, c in reasons]
