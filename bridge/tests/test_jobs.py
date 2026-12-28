from fastapi.testclient import TestClient

from app.main import app, get_connector

JOB = {"auftrag_id": "A-1001", "kunde": "Muster GmbH", "leistung": "Wartung", "betrag": 120.5}


class Fake:
    def __init__(self, existing=None):
        self.created = []
        self.existing = existing

    def find(self, key):
        return self.existing

    def create(self, key, kunde, leistung, betrag_cent):
        self.created.append(key)
        return f"RE-{len(self.created):04d}"


def client_with(fake):
    app.dependency_overrides[get_connector] = lambda: fake
    return TestClient(app)


def test_same_job_twice_creates_one_invoice():
    fake = Fake()
    c = client_with(fake)
    a = c.post("/jobs", json=JOB).json()
    b = c.post("/jobs", json=JOB).json()
    assert a["duplicate"] is False and b["duplicate"] is True
    assert len(fake.created) == 1 and a["legacy_nummer"] == b["legacy_nummer"]


def test_invoice_already_in_target_system_is_not_created_again():
    fake = Fake(existing="RE-0099")
    c = client_with(fake)
    r = c.post("/jobs", json=JOB).json()
    assert fake.created == [] and r["legacy_nummer"] == "RE-0099"


def test_failed_job_can_be_retried():
    class Broken(Fake):
        def create(self, *args, **kwargs):
            raise RuntimeError("legacy down")

    c = client_with(Broken())
    assert c.post("/jobs", json=JOB).json()["status"] == "failed"
    fixed = Fake()
    c = client_with(fixed)
    r = c.post("/jobs/A-1001/retry").json()
    assert r["status"] == "done" and len(fixed.created) == 1
