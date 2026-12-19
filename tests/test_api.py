import os
import tempfile

os.environ["DW_LABELS_DB"] = os.path.join(tempfile.mkdtemp(), "labels.db")

from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402

client = TestClient(app)


def test_queue_sorted_and_flagged():
    rows = client.get("/api/listings").json()
    assert rows and all(r["flagged"] for r in rows)
    assert [r["risk"] for r in rows] == sorted((r["risk"] for r in rows), reverse=True)


def test_decision_becomes_label():
    lid = client.get("/api/listings").json()[0]["listing_id"]
    assert client.post(f"/api/listings/{lid}/decision", json={"decision": "accept"}).status_code == 200
    labels = client.get("/api/labels").json()
    assert labels[-1]["listing_id"] == lid and labels[-1]["decision"] == "accept"
    assert client.post("/api/listings/nope/decision", json={"decision": "accept"}).status_code == 404
