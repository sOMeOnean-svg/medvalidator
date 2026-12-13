from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from validator.api.app import create_app  # noqa: E402
from validator.application.ports import StorageError  # noqa: E402
from validator.domain.rules import ALL_RULES  # noqa: E402
from validator.infrastructure.config_loader import load_config  # noqa: E402
from validator.infrastructure.parsers import parse_message  # noqa: E402
from validator.infrastructure.repositories.memory import InMemoryRepository  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CONFIG = load_config(ROOT / "config" / "ranges.yaml")


def sample(rel):
    return (ROOT / "samples" / rel).read_bytes()


def make_client(repo=None):
    repo = repo or InMemoryRepository()
    return TestClient(create_app(repo, CONFIG, parse_message, ALL_RULES)), repo


def test_health():
    client, _ = make_client()
    assert client.get("/health").json() == {"status": "ok"}


def test_valid_message_is_accepted_and_stored():
    client, repo = make_client()
    body = client.post("/validate?source=lab", content=sample("valid/oru_r01.hl7")).json()
    assert (body["status"], body["stored"], body["errors"], body["warnings"]) == ("accepted", True, 0, 0)
    assert repo.messages[0].source == "lab"


def test_invalid_message_returns_issues_with_explanations():
    client, _ = make_client()
    response = client.post("/validate", content=sample("invalid/hl7_pulse_too_high.hl7"))
    body = response.json()
    assert response.status_code == 200 and body["status"] == "rejected"
    assert body["issues"][0]["code"] == "RNG-002" and body["issues"][0]["explanation"]


def test_empty_body_is_rejected_not_crashed():
    client, _ = make_client()
    assert client.post("/validate", content=b"").json()["issues"][0]["code"] == "PRS-001"


def test_message_can_be_read_back_and_unknown_id_gives_404():
    client, _ = make_client()
    stored = client.post("/validate", content=sample("invalid/hl7_pulse_too_high.hl7")).json()["id"]
    assert client.get("/messages/%s" % stored).json()["issues"][0]["code"] == "RNG-002"
    assert client.get("/messages/999").status_code == 404


def test_summary_and_csv():
    client, _ = make_client()
    client.post("/validate", content=sample("valid/oru_r01.hl7"))
    client.post("/validate", content=sample("invalid/hl7_pulse_too_high.hl7"))
    summary = client.get("/reports/summary").json()
    assert summary["total"] == 2 and summary["by_status"]["rejected"] == 1
    csv_response = client.get("/reports/summary.csv")
    assert csv_response.content.startswith(b"\xef\xbb\xbf") and b"RNG-002" in csv_response.content
    assert client.get("/reports/summary?date_from=bad").status_code == 422


def test_patient_directory_import():
    client, _ = make_client()
    data = "Код;Фамилия\r\nP777;Петров\r\n".encode("utf-8-sig")
    assert client.post("/patients/import", content=data).json() == {"imported": 1}
    body = client.post("/validate", content=sample("valid/oru_r01.hl7")).json()
    assert body["status"] == "accepted_with_warnings" and body["issues"][0]["code"] == "WRN-002"
    assert client.post("/patients/import", content=b"abc").status_code == 400


def test_database_failure_gives_503_but_keeps_validation_result():
    class Broken:
        def __getattr__(self, name):
            def fail(*args, **kwargs):
                raise StorageError("нет связи с базой")
            return fail
    client, _ = make_client(Broken())
    response = client.post("/validate", content=sample("invalid/hl7_pulse_too_high.hl7"))
    body = response.json()
    assert response.status_code == 503 and body["stored"] is False and body["storage_error"] == "нет связи с базой"
    assert body["status"] == "rejected" and body["issues"][0]["code"] == "RNG-002"
    assert client.get("/reports/summary").status_code == 503
