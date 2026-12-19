from directorywatch.matching import match_listing, norm_addr, norm_name


def test_normalisation():
    assert norm_name("Dr. Maya Patel, MD") == norm_name("patel maya")
    assert norm_addr("12 Oak Avenue Suite 4") == "12 oak ave ste 4"


def test_match_blocks_on_zip_and_scores():
    cands = [
        {"npi": "1", "name": "Maya Patel", "address": "12 Oak Ave", "zip": "43215"},
        {"npi": "2", "name": "Maya Patel", "address": "12 Oak Ave", "zip": "45402"},
        {"npi": "3", "name": "Omar Haddad", "address": "400 Main St", "zip": "43215"},
    ]
    rec, s = match_listing({"name": "Dr. Maya Patel", "address": "12 Oak Avenue", "zip": "43215-1100"}, cands)
    assert rec["npi"] == "1" and s > 0.95
    rec, _ = match_listing({"name": "Grace Kim", "address": "9 Lake St", "zip": "43215"}, cands)
    assert rec is None
