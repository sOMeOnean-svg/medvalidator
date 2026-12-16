"""Результат проверки не теряется при недоступной базе: сохраняется в файл, затем пишется командой retry-pending."""
from datetime import datetime, timezone
from pathlib import Path

import pytest

from validator.application.ports import StorageError
from validator.application.process import SPOOLED_TEXT, process_message
from validator.cli import main
from validator.domain.rules import ALL_RULES
from validator.infrastructure.config_loader import load_config
from validator.infrastructure.parsers import parse_message
from validator.infrastructure.repositories.memory import InMemoryRepository
from validator.infrastructure.spool import FileSpool

ROOT = Path(__file__).resolve().parent.parent
CONFIG = load_config(ROOT / "config" / "ranges.yaml")
NOW = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)


class FailingRepository:
    def __getattr__(self, name):
        def fail(*args, **kwargs):
            raise StorageError("нет связи с базой")
        return fail


def sample(rel):
    return (ROOT / "samples" / rel).read_bytes()


def run(repo, rel, spool):
    return process_message(sample(rel), "lab", repo, parse_message, ALL_RULES, CONFIG, now=NOW, spool=spool)


def test_file_spool_round_trip(tmp_path):
    spool = FileSpool(tmp_path / "pending")
    assert spool.pending() == []
    token = spool.put({"control_id": "Я1", "issues": []})
    assert spool.pending() == [token] and spool.read(token)["control_id"] == "Я1"
    spool.remove(token)
    assert spool.pending() == []


def test_result_is_kept_when_database_is_down(tmp_path):
    spool = FileSpool(tmp_path)
    outcome = run(FailingRepository(), "invalid/hl7_pulse_too_high.hl7", spool)
    assert outcome.stored_id is None and outcome.spooled and outcome.storage_error == SPOOLED_TEXT
    record = spool.read(spool.pending()[0])
    assert record["status"] == "rejected" and record["fmt"] == "hl7"
    assert [i["code"] for i in record["issues"]] == ["RNG-002"]


def test_without_spool_result_is_only_returned():
    outcome = run(FailingRepository(), "valid/oru_r01.hl7", None)
    assert not outcome.spooled and outcome.storage_error == "нет связи с базой"
    assert outcome.check.status.value == "accepted"


def test_broken_spool_keeps_original_error(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("не папка", encoding="utf-8")
    outcome = run(FailingRepository(), "valid/oru_r01.hl7", FileSpool(blocker / "pending"))
    assert not outcome.spooled and outcome.storage_error == "нет связи с базой"


def test_retry_pending_writes_results_to_database(tmp_path):
    spool = FileSpool(tmp_path)
    run(FailingRepository(), "invalid/hl7_pulse_too_high.hl7", spool)
    run(FailingRepository(), "valid/oru_r01.hl7", spool)
    repo, lines = InMemoryRepository(), []
    assert main(["retry-pending"], repo=repo, config=CONFIG, out=lines.append, spool=spool) == 0
    assert [m.status for m in repo.messages] == ["rejected", "accepted"]
    assert [i.rule_code for i in repo.issues] == ["RNG-002"] and repo.issues[0].path == "OBX[1]-5"
    assert spool.pending() == [] and lines[-1] == "записано в базу: 2 из 2"


def test_retry_pending_keeps_files_if_database_still_down(tmp_path):
    spool = FileSpool(tmp_path)
    run(FailingRepository(), "valid/oru_r01.hl7", spool)
    lines = []
    assert main(["retry-pending"], repo=FailingRepository(), config=CONFIG, out=lines.append, spool=spool) == 1
    assert len(spool.pending()) == 1


def test_api_reports_spooled_result(tmp_path):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    from validator.api.app import create_app
    client = TestClient(create_app(FailingRepository(), CONFIG, parse_message, ALL_RULES, spool=FileSpool(tmp_path)))
    response = client.post("/validate?source=lab", content=sample("valid/oru_r01.hl7"))
    body = response.json()
    assert response.status_code == 503 and body["spooled"] is True and body["status"] == "accepted"
    assert len(list(tmp_path.glob("*.json"))) == 1
