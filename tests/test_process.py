from datetime import datetime, timezone
from pathlib import Path

from validator.application.ports import PatientRecord, StorageError
from validator.application.process import process_message
from validator.domain.rules import ALL_RULES
from validator.infrastructure.config_loader import load_config
from validator.infrastructure.parsers import parse_message
from validator.infrastructure.repositories.memory import InMemoryRepository

ROOT = Path(__file__).resolve().parent.parent
CONFIG = load_config(ROOT / "config" / "ranges.yaml")
NOW = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)


def run(repo, rel, source=""):
    data = (ROOT / "samples" / rel).read_bytes()
    return process_message(data, source, repo, parse_message, ALL_RULES, CONFIG, now=NOW)


def codes(outcome):
    return sorted(i.code for i in outcome.check.issues)


class FailingRepository:
    """База недоступна: любое обращение завершается StorageError."""

    def __getattr__(self, name):
        def fail(*args, **kwargs):
            raise StorageError("нет связи с базой")
        return fail


def test_valid_message_is_saved_as_accepted():
    repo = InMemoryRepository()
    outcome = run(repo, "valid/oru_r01.hl7")
    assert outcome.stored_id == 1 and outcome.check.status.value == "accepted"
    stored = repo.messages[0]
    assert (stored.control_id, stored.source, stored.fmt) == ("MSG0001", "LAB/CITY_HOSP", "hl7")


def test_rejected_message_is_saved_with_issues():
    repo = InMemoryRepository()
    outcome = run(repo, "invalid/hl7_pulse_too_high.hl7")
    assert outcome.check.status.value == "rejected" and outcome.stored_id == 1
    assert [i.rule_code for i in repo.issues] == ["RNG-002"]
    assert repo.issues[0].path == "OBX[1]-5" and repo.issues[0].explanation


def test_unparsable_input_is_saved_with_fallback_fields():
    repo = InMemoryRepository()
    run(repo, "invalid/empty.hl7", source="ward-1")
    assert (repo.messages[0].source, repo.messages[0].fmt, repo.messages[0].status) == ("ward-1", "unknown", "rejected")


def test_second_copy_of_accepted_message_is_duplicate():
    repo = InMemoryRepository()
    run(repo, "valid/oru_r01.hl7")
    again = run(repo, "valid/oru_r01.hl7")
    assert codes(again) == ["CON-001"] and again.check.status.value == "rejected"


def test_rejected_message_does_not_block_corrected_resend():
    repo = InMemoryRepository()
    assert run(repo, "invalid/hl7_no_patient_id.hl7").check.status.value == "rejected"
    assert run(repo, "valid/oru_r01.hl7").check.status.value == "accepted"


def test_unknown_patient_warning_only_when_directory_is_loaded():
    repo = InMemoryRepository()
    assert run(repo, "valid/oru_r01.hl7").check.issues == ()
    repo = InMemoryRepository()
    repo.replace_patients([PatientRecord("P777")])
    outcome = run(repo, "valid/oru_r01.hl7")
    assert codes(outcome) == ["WRN-002"] and outcome.check.status.value == "accepted_with_warnings"
    repo.replace_patients([PatientRecord("P001")])
    assert run(repo, "valid/bundle.json").check.status.value == "accepted"


def test_storage_failure_keeps_validation_result():
    outcome = run(FailingRepository(), "invalid/hl7_pulse_too_high.hl7")
    assert outcome.stored_id is None and outcome.storage_error == "нет связи с базой"
    assert codes(outcome) == ["RNG-002"] and outcome.check.status.value == "rejected"


def test_storage_failure_on_valid_message_does_not_raise():
    outcome = run(FailingRepository(), "valid/oru_r01.hl7")
    assert outcome.stored_id is None and outcome.check.status.value == "accepted"
