"""NPI validation.

An NPI is 10 digits: a 9-digit identifier plus a Luhn check digit. The check
digit is computed as if the number carried the ISO health-industry prefix
80840 (CMS, "Requirements for NPI check digit").
"""

_PREFIX = "80840"


def npi_check_digit(base9: str) -> int:
    """Return the Luhn check digit for a 9-digit NPI base."""
    if len(base9) != 9 or not base9.isdigit():
        raise ValueError("NPI base must be 9 digits")
    total = 0
    # Walk right-to-left; the rightmost payload digit is doubled.
    for i, ch in enumerate(reversed(_PREFIX + base9)):
        d = int(ch)
        if i % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return (10 - total % 10) % 10


def is_valid_npi(npi: object) -> bool:
    """True when `npi` is a well-formed NPI with a correct check digit."""
    if npi is None:
        return False
    s = str(npi).strip()
    if len(s) != 10 or not s.isdigit() or s[0] not in "12":
        return False
    return npi_check_digit(s[:9]) == int(s[9])
