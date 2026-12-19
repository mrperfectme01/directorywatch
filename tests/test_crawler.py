from directorywatch.crawler.plannet import flatten_bundle

BUNDLE = {
    "resourceType": "Bundle", "type": "searchset",
    "entry": [
        {"resource": {"resourceType": "PractitionerRole", "id": "r1",
                      "practitioner": {"reference": "Practitioner/p1"},
                      "location": [{"reference": "Location/l1"}],
                      "specialty": [{"coding": [{"code": "207Q00000X", "display": "Family Medicine"}]}]}},
        {"resource": {"resourceType": "Practitioner", "id": "p1",
                      "identifier": [{"system": "http://hl7.org/fhir/sid/us-npi", "value": "1234567893"}],
                      "name": [{"given": ["Maya"], "family": "Patel"}]}},
        {"resource": {"resourceType": "Location", "id": "l1",
                      "address": {"line": ["12 Oak Ave"], "city": "Columbus", "state": "OH", "postalCode": "43215"}}},
    ],
}


def test_flatten_bundle():
    [row] = flatten_bundle(BUNDLE, plan="test-plan")
    assert row["npi"] == "1234567893"
    assert row["name"] == "Maya Patel"
    assert row["specialty_text"] == "Family Medicine"
    assert (row["address"], row["zip"]) == ("12 Oak Ave", "43215")
